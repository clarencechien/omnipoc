// Discrete contact refinement for the rigged pose, in metres.
#include "../reel/solver.cpp"
V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
struct Box{
    V lo,hi;
    Box(V a,V b,float h):
        lo{std::min(a.x,b.x)-h,std::min(a.y,b.y)-h,std::min(a.z,b.z)-h},
        hi{std::max(a.x,b.x)+h,std::max(a.y,b.y)+h,std::max(a.z,b.z)+h}{}
    bool near(const Box& b)const{
        return lo.x<=b.hi.x && hi.x>=b.lo.x && lo.y<=b.hi.y &&
               hi.y>=b.lo.y && lo.z<=b.hi.z && hi.z>=b.lo.z;
    }
};
struct Tree {
    struct Item {Box box; int id;};
    struct Node {Box box; int first,last,child;};
    std::vector<Item> items;
    std::vector<Node> nodes;
    std::vector<std::pair<int,int>> contacts;
    V* p;
    const float* r;
    int make(int a,int b){
        V x=items[a].box.lo,y=items[a].box.hi;
        for(int i=a+1;i<b;i++){
            auto& z=items[i].box;
            x={std::min(x.x,z.lo.x),std::min(x.y,z.lo.y),std::min(x.z,z.lo.z)};
            y={std::max(y.x,z.hi.x),std::max(y.y,z.hi.y),std::max(y.z,z.hi.z)};
        }
        int n=nodes.size();nodes.push_back({Box(x,y,0),a,b,-1});
        if(b-a>5){
            V d=y-x;
            int k=d.x>d.y?(d.x>d.z?0:2):(d.y>d.z?1:2);
            auto val=[&](const Box& a){
                return k==0?a.lo.x+a.hi.x:(k==1?a.lo.y+a.hi.y:a.lo.z+a.hi.z);
            };
            int mid=(a+b)/2;
            std::nth_element(items.begin()+a,items.begin()+mid,items.begin()+b,[&](const Item& u,const Item& v){
                return val(u.box)<val(v.box);
            });
            make(a,mid);int next=make(mid,b);
            nodes[n].child=next;
        }
        return n;
    }
    void visit(int a,int b){
        const Node& x=nodes[a];const Node& y=nodes[b];
        if(!x.box.near(y.box))return;
        if(a==b&&x.child>=0){
            visit(a+1,a+1);visit(x.child,x.child);visit(a+1,x.child);return;
        }
        if(x.child>=0 && x.last-x.first>=y.last-y.first){
            visit(a+1,b);visit(x.child,b);return;
        }
        if(y.child>=0){
            visit(a,b+1);visit(a,y.child);return;
        }
        for(int l=x.first;l<x.last;l++)for(int k=a==b?l+1:y.first;k<y.last;k++){
            if(!items[l].box.near(items[k].box))continue;
            int i=items[l].id,j=items[k].id;
            if(abs(i-j)<=1 && i/11==j/11)continue;
            // Cull pairs on opposite sides of the plane of their directions.
            V normal=cross(p[i+1]-p[i],p[j+1]-p[j]);
            float q=(p[i]-p[j]).dot(normal),gap=r[i]+r[j]+.00018f;
            if(q*q<=gap*gap*normal.norm2())contacts.emplace_back(i,j);
        }
    }
};
extern "C" void fibers(int n,V* p,const float* w,const float* r,int steps,double* stats){
    std::vector<V> goal(p,p+n);
    std::vector<float> radii(n);
    Tree tree;
    tree.p=p;tree.r=radii.data();
    tree.items.reserve(n);tree.nodes.reserve(n);tree.contacts.reserve(5*n);
    for(int i=0;i<n-1;i++){
        if(i%11==10)continue;
        radii[i]=std::max(r[i],r[i+1]);
        tree.items.push_back({Box(p[i],p[i+1],radii[i]+.00009f),i});
    }
    tree.make(0,tree.items.size());tree.visit(0,0);
    for(int pass=0;pass<steps;pass++){
        if(pass)for(int i=0;i<n-1;i++){
            if(i%11==10)continue;
            V v=p[i+1]-p[i];
            float k=std::sqrt((goal[i+1]-goal[i]).norm2()/(1e-16f+v.norm2()));
            V dp=v*(.47f*(1-k)/(w[i]+w[i+1]));
            p[i]=p[i]+dp*w[i];p[i+1]=p[i+1]-dp*w[i+1];
        }
        for(auto [i,j]:tree.contacts)if(separate(p,w,i,j,radii[i]+radii[j]))stats[pass]++;
    }
}
struct Tri {int a,b,c;};
struct Line{int a,b;};
struct Projector {
    V* p;const float* w;const int* group;
    static constexpr float gap=.00165f;
    bool project(int a,int b,int c,int d,float u,float v,float x,float y,V normal){
        V n=p[a]*u+p[b]*v+p[c]*x+p[d]*y;
        float len=n.norm2();
        if(len>=gap*gap)return false;
        float m=w[a]*u*u+w[b]*v*v+w[c]*x*x+w[d]*y*y;
        if(m<1e-4f)return false;
        if(len<1e-16f){
            if(normal.norm2()<1e-20f)return false;
            n=normal*(1e-7f/std::sqrt(normal.norm2()));len=n.norm2();
        }
        V push=bound(n*((gap/std::sqrt(len)-1)*.74f/m),gap*1.3f);
        p[a]=p[a]+push*(w[a]*u);p[b]=p[b]+push*(w[b]*v);
        p[c]=p[c]+push*(w[c]*x);p[d]=p[d]+push*(w[d]*y);
        return true;
    }
    bool vt(int i,Tri t){
        auto [a,b,c]=t;
        if(i==a||i==b||i==c)return false;
        V u=p[b]-p[a],v=p[c]-p[a],r=p[i]-p[a];
        V normal=cross(u,v);
        float q=normal.norm2(),h=r.dot(normal);
        if(q<1e-18f || h*h>=gap*gap*q)return false;
        float x=cross(r,v).dot(normal)/q,y=cross(u,r).dot(normal)/q;
        return x>=0&&y>=0&&x+y<=1&&project(i,a,b,c,1,x+y-1,-x,-y,normal);
    }
    bool ee(Line l,Line k){
        auto [a,b]=l;auto [c,d]=k;
        if(a==c||a==d||b==c||b==d)return false;
        V u=p[b]-p[a],v=p[d]-p[c],r=p[a]-p[c];
        float A=u.norm2()+1e-15f,B=u.dot(v),C=v.norm2()+1e-15f,D=u.dot(r),E=v.dot(r);
        float det=A*C-B*B;
        float s=det>1e-7f*A*C?clamp((B*E-C*D)/det):0.f;
        float t=(E+B*s)/C;
        if(t<0||t>1){t=clamp(t);s=clamp((B*t-D)/A);}
        return project(a,b,c,d,1-s,s,t-1,-t,cross(u,v));
    }
};
extern "C" void cloth(int n,V* p,const float* w,const int* part,int nt,const Tri* tri,
                     int ne,const Line* edge,const int* lining,const V* axis,double* stats){
    Projector solver{p,w,part};
    Cells grid(std::max(n+nt,ne),.033f);
    std::vector<Box> box(ne,Box({},{},0));
    std::vector<V> rest(p,p+n);
    for(int pass=0;pass<2;pass++){
        grid.clear();
        for(int i=0;i<n;i++)grid.insert(i,p[i],p[i],0,[](int){});
        for(int i=0;i<nt;i++){
            auto t=tri[i];Box b(p[t.a],p[t.b],0);
            Box l(b.lo,p[t.c],.002f),h(b.hi,p[t.c],.002f);
            grid.insert(n+i,l.lo,h.hi,0,[&](int j){
                if(j<n && solver.vt(j,t))stats[part[j]==part[t.a]?0:1]++;
            });
        }
        grid.clear();
        for(int i=0;i<ne;i++){
            auto e=edge[i];Box& b=box[i]=Box(p[e.a],p[e.b],.001f);
            grid.insert(i,b.lo,b.hi,0,[&](int j){
                if(b.near(box[j])&&solver.ee(e,edge[j]))stats[part[e.a]==part[edge[j].a]?2:3]++;
            });
        }
        // Bound departures from the simulated cloth target. Paired vertices
        // form a unilateral stack against a moving interior support surface.
        for(int i=0;i<n;i++)p[i]=rest[i]+bound(p[i]-rest[i],.0035f*w[i]);
        for(int i=0;i<n;i++){
            int j=lining[i];if(j<0)continue;
            V d=axis[i];float q=(p[j]-rest[j]).dot(d);
            if(q<-.0012f){p[j]=p[j]-d*(q+.0012f);stats[4]++;}
            float loss=.0033f-(p[i]-p[j]).dot(d);
            if(loss>0 && w[i]+w[j]>0){
                float inner=std::min(q+.0012f,loss*w[j]/(w[i]+w[j]));
                if(w[j]>0)p[j]=p[j]-d*std::max(0.f,inner);
                if(w[i]>0)p[i]=p[i]+d*std::min(.0025f,loss-std::max(0.f,inner));
                stats[5]++;
            }
        }
    }
}

// Independent post-solve measurement. Rebuild the BVH in the final pose;
// frozen candidate pairs from the solver cannot be used to certify clearance.
extern "C" void remaining(int n,V* p,const float* r,double* results){
    Tree tree;
    std::vector<float> radii(n);
    tree.p=p;tree.r=radii.data();
    for(int i=0;i<n-1;i++){
        if(i%11==10)continue;
        radii[i]=std::max(r[i],r[i+1]);
        tree.items.push_back({Box(p[i],p[i+1],radii[i]),i});
    }
    tree.make(0,tree.items.size());tree.visit(0,0);
    for(auto [i,j]:tree.contacts){
        V u=p[i+1]-p[i],v=p[j+1]-p[j],d=p[i]-p[j];
        float a=u.norm2()+1e-15f,b=u.dot(v),c=v.norm2()+1e-15f;
        float e=u.dot(d),f=v.dot(d),det=a*c-b*b;
        float s=det>1e-7f*a*c?clamp((b*f-c*e)/det):0.f;
        float t=(f+b*s)/c;
        if(t<0||t>1){t=clamp(t);s=clamp((b*t-e)/a);}
        float depth=radii[i]+radii[j]-std::sqrt((d+u*s-v*t).norm2());
        if(depth>.0001f)results[0]++;
        if(depth>.0002f)results[1]++;
        if(depth>0)results[2]+=depth*1000;
    }
}
