// Guide dynamics and contact for the actual tapered curves rendered by Cycles.
// Co-rotating frame, SI units. No dependence on simulation state at seek time.
// See SOURCES.md for the references on rest-shape matching and propagation.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

namespace hair {
using std::vector;
struct V {
    float x=0,y=0,z=0;
    V operator+(V b) const { return {x+b.x,y+b.y,z+b.z}; }
    V operator-(V b) const { return {x-b.x,y-b.y,z-b.z}; }
    V operator*(float s) const {return {x*s,y*s,z*s};}
    V& operator+=(V b){return *this=*this+b;}
    V& operator-=(V b){return *this=*this-b;}
    V cross(V v) const {return {y*v.z-z*v.y,z*v.x-x*v.z,x*v.y-y*v.x};}
    float dot(V v)const{return x*v.x+y*v.y+z*v.z;}
    float sq() const{return dot(*this);}
    float norm() const{return std::sqrt(sq());}
    V unit()const{return *this*(1/std::max(1.e-11f,norm()));}
    V bound(float r)const{return sq()>r*r?(*this)*(r/norm()):*this;}
};
inline float sat(float t){return std::clamp(t,0.f,1.f);}
inline V blend(V a,V b,float t){return a+(b-a)*t;}
struct Range {int begin,end;};
struct Collider {V a;float r;V b;float s;};
struct Params {float massInv, travel, damping, spring, radius;};
static_assert(sizeof(Collider)==32 && sizeof(V)==12 && sizeof(Params)==20);

inline V transport(V a,V b,V x){
    // Shortest turn from the fitted tangent to the simulated one.
    const V cross=a.cross(b);
    return x+cross.cross(x)+cross.cross(cross.cross(x))*(1.f/std::max(.0001f,1.f+a.dot(b)));
}
inline void length(V &a,V &b,float d,float s,float t,float k) {
    V ray=b-a;
    const float mag=ray.norm();
    if(mag<1.e-9f || s+t<=0)return;
    V push=ray*((1.f-d/mag)*k/(s+t));
    b-=push*t;
    a+=push*s;
}
inline V contact(V p,const Collider&c,float extra) {
    V axis=c.b-c.a;
    float t=sat((p-c.a).dot(axis)/std::max(axis.sq(),1.e-10f));
    float r=c.r+t*(c.s-c.r)+extra;
    V d=p-blend(c.a,c.b,t);
    return d.sq()<r*r ? d.unit()*(r-d.norm()) : V{};
}
struct Pair { int a,b; float limit; };
struct Bins {
    static constexpr int slots=65536;
    vector<int> head,next;
    explicit Bins(int n):head(slots),next(n){}
    int box(int x,int y,int z) {
        return (3720711u*unsigned(x)^19349663u*unsigned(y)^83492791u*unsigned(z))&(slots-1);
    }
    void pairs(int n,const V* x,const V* rest,const Params* m,const int* lock,vector<Pair>&e) {
        e.clear();std::fill(head.begin(),head.end(),-1);
        for(int i=0;i<n;++i){
            const V u=x[i]*(1.f/.021f);
            int a=int(std::floor(u.x)), b=int(std::floor(u.y)), c=int(std::floor(u.z));
            if(m[i].massInv>0) {
                for(int j=a-1;j<=a+1;j++)for(int k=b-1;k<=b+1;k++)for(int l=c-1;l<=c+1;l++)
                for(int t=head[box(j,k,l)];t>=0;t=next[t]){
                    if(lock[t]==lock[i])continue;
                    float r=std::min(.017f,.55f*(m[i].radius+m[t].radius));
                    if((x[i]-x[t]).sq()>(r+.0038f)*(r+.0038f))continue;
                    // Interlocked tufts are an intentional part of the sculpt.
                    // Preserve that spacing instead of inflating the coiffure.
                    r=std::min(r,.964f*(rest[i]-rest[t]).norm());
                    if(r>.0004f)e.push_back({i,t,r});
                }
            }
            int code=box(a,b,c);
            next[i]=head[code];head[code]=i;
        }
    }
};
}

extern "C" void guides(int frames,int n,int locks,int obstacles,float fps,
    const hair::V* rest,const hair::Range* ranges,const hair::Params* props,const int* owners,
    const hair::V* accel,const hair::Collider* caps,hair::V* offsets,double* metrics) {
    using namespace hair;
    const int sub=3;
    const float h=1.f/(sub*fps);
    vector<V> x(rest,rest+n),old(x),v(n);
    vector<float>d(n);
    vector<Pair>pairs;
    Bins search(n);
    for(int i=1;i<n;i++)d[i]=(rest[i]-rest[i-1]).norm();
    vector<Collider> body(obstacles);
    for(int f=0;f<frames;f++){
        for(int step=0;step<sub;step++){
            const int prev=std::max(0,f-1);
            const float u=(step+1.f)/sub;
            for(int k=0;k<obstacles;k++){
                auto &p=body[k];
                p=caps[f*obstacles+k];
                auto q=caps[prev*obstacles+k];
                p.a=blend(q.a,p.a,u);p.b=blend(q.b,p.b,u);
            }
            for(int i=0;i<n;i++){
                auto m=props[i];
                if(m.massInv==0)continue;
                // The co-moving guide already follows the skull. Diminish
                // inertial lag for a sudden shock at the root.
                V a=blend(accel[prev*n+i],accel[f*n+i],u);
                const float absorb=sat((a.norm()-11.f)*.047f);
                v[i]=v[i]*std::exp(-m.damping*h)+a.bound(20.f)*(m.massInv*h*(1-.76f*absorb));
                old[i]=x[i];
                x[i]+=v[i]*h;
                x[i]=blend(x[i],rest[i],1.f-std::exp(-m.spring*h*h));
            }
            search.pairs(n,x.data(),rest,props,owners,pairs);
            for(int pass=0;pass<4;pass++) {
                for(int k=0;k<locks;k++){
                    const auto r=ranges[k];
                    // Carry rest curvature in the frame of the previous link.
                    for(int j=r.begin+2;j<r.end;j++){
                        if(props[j].massInv==0)continue;
                        V a=(rest[j-1]-rest[j-2]).unit();
                        V b=(x[j-1]-x[j-2]).unit();
                        V error=transport(a,b,rest[j]-rest[j-1])-(x[j]-x[j-1]);
                        const float left=props[j-1].massInv,right=props[j].massInv;
                        error=error*(.239f/(left+right));
                        x[j]+=error*right;x[j-1]-=error*left;
                    }
                    for(int j=r.begin+1;j<r.end;j++){
                        int i=pass%2? r.end+r.begin-j:j;
                        length(x[i-1],x[i],d[i],props[i-1].massInv,props[i].massInv,.89f);
                    }
                }
                for(auto pair:pairs) {
                    const int i=pair.a,j=pair.b;
                    if((x[i]-x[j]).sq()>=pair.limit*pair.limit)continue;
                    length(x[i],x[j],pair.limit,props[i].massInv,props[j].massInv,.358f);
                    ++metrics[0];
                }
                for(int i=0;i<n;i++){
                    auto m=props[i];
                    if(m.massInv==0)continue;
                    V delta=x[i]-rest[i];
                    x[i]=rest[i]+delta.bound(m.travel);
                    if(m.travel<.005f && rest[i].z>-.032f)continue;
                    for(const auto& c:body){
                        V p=contact(x[i],c,std::min(.028f,m.radius*.86f)+.002f);
                        if(p.sq()>1.e-14f){
                            x[i]+=p*(.614f*std::min(1.f,6*m.massInv));
                            ++metrics[1];
                        }
                    }
                }
            }
            for(int i=0;i<n;++i){
                if(!props[i].massInv)continue;
                x[i]=rest[i]+(x[i]-rest[i]).bound(props[i].travel*1.27f);
                v[i]=((x[i]-old[i])*(1.f/h)).bound(1.45f);
            }
        }
        for(int i=0;i<n;++i)offsets[f*n+i]=x[i]-rest[i];
    }
}

namespace hair {
struct Contact {int i,j;};
struct Span {V lo,hi;};
struct Bucket {int seg,next;uint32_t cell;};
struct I {
    int x,y,z;
    I(V p):x(int((p.x+1.f)*250)),y(int((p.y+1.f)*250)),z(int((p.z+1.f)*250)){}
};
struct Candidate {
    const int i,j;
    const V a,b;
    float u,v;
    V delta;
    float limit;
    Candidate(int i,int j,const V* x,const float* r):
        i(i),j(j),a(x[i+1]-x[i]),b(x[j+1]-x[j]){
        // Closest pair on closed segments, including the parallel limit.
        const V p=x[i]-x[j];
        const float l=std::max(1.e-17f,a.sq()),m=a.dot(b),n=std::max(1.e-17f,b.sq());
        const float d=a.dot(p),e=b.dot(p),det=l*n-m*m;
        u=(det>l*n*1.e-6f)?sat((m*e-n*d)/det):0;
        v=(m*u+e)/n;
        if(v<0){v=0;u=sat(-d/l);}
        else if(v>1){v=1;u=sat((m-d)/l);}
        delta=p+a*u-b*v;
        limit=(1-u)*r[i]+u*r[i+1]+(1-v)*r[j]+v*r[j+1];
    }
    float distance()const{return delta.norm()-limit;}
    void solve(V* x,const float* w,float separation)const {
        if(delta.sq()>=separation*separation)return;
        const float t=delta.norm();
        const V dir=t<.0000001f ? a.cross(b).unit() : delta*(1.f/t);
        const float A=w[i]*(1.f-u),B=w[i+1]*u,C=w[j]*(1.f-v),D=w[j+1]*v;
        const float m=(1.f-u)*A+u*B+(1.f-v)*C+v*D;
        if(m<1.e-6f)return;
        const V push=dir*(.92f*(separation-t)/m);
        x[i]+=push*A;x[i+1]+=push*B;
        x[j]-=push*C;x[j+1]-=push*D;
    }
};
struct Broad {
    static constexpr int slots=1<<20;
    vector<int> head;
    vector<Bucket> entries;
    vector<Span> spans;
    Broad(int n):head(slots,-1),spans(n){entries.reserve(6*n);}
    void insert(int i,const V* x,const float* r,const int* strand,vector<Contact>& pairs) {
        V a=x[i],b=x[i+1];
        float pad=std::max(r[i],r[i+1])+.000100f;
        Span s={{std::min(a.x,b.x)-pad,std::min(a.y,b.y)-pad,std::min(a.z,b.z)-pad},
                {std::max(a.x,b.x)+pad,std::max(a.y,b.y)+pad,std::max(a.z,b.z)+pad}};
        spans[i]=s;
        I lo(s.lo),hi(s.hi);
        for(int z=lo.z;z<=hi.z;z++)
        for(int y=lo.y;y<=hi.y;y++)
        for(int k=lo.x;k<=hi.x;k++){
            // Within this head-local domain ten bits per axis suffice.
            uint32_t id=uint32_t(k) | (uint32_t(y)<<10) | (uint32_t(z)<<20);
            unsigned h=unsigned(k*1u*73856093u^y*1u*19349663u^z*1u*83492791u)&(slots-1);
            for(int j=head[h];j>=0;j=entries[j].next) {
                Bucket e=entries[j];
                if(e.cell!=id)continue;
                int other=e.seg;
                if(strand[i]==strand[other] && i-other<=3)continue;
                Span q=spans[other];
                if(s.lo.x>q.hi.x || s.hi.x<q.lo.x || s.lo.y>q.hi.y || s.hi.y<q.lo.y ||
                   s.lo.z>q.hi.z || s.hi.z<q.lo.z)continue;
                I corner(q.lo);
                if(k!=std::max(lo.x,corner.x)||y!=std::max(lo.y,corner.y)||z!=std::max(lo.z,corner.z))continue;
                auto diff=Candidate(i,other,x,r);
                float tol=diff.limit+.000184f;
                if(diff.delta.sq()<tol*tol)pairs.push_back({i,other});
            }
            entries.push_back({i,head[h],id});head[h]=int(entries.size()-1);
        }
    }
};
}

extern "C" void follow(int n,int strands,int passes,const hair::V* rest,const hair::V* offset,
                       const int* guide,const float* radius,const hair::Range* cuts, const float* elastic,
                       hair::V* x,double* metrics) {
    using namespace hair;
    // Each fibre retains its drafted root offset, flow and terminal taper.
    // Use the guide only as its inertial target. Distinct filaments then
    // interact, including between different locks and material colours.
    vector<V> target(n);
    vector<float> l(n),w(n);
    vector<int> id(n);
    for(int k=0;k<strands;k++) {
        auto r=cuts[k];
        for(int i=r.begin;i<r.end;++i){
            target[i]=x[i]=rest[i]+offset[guide[i]];
            id[i]=k;
            // Let the root settle at bind time. A tiny compliance at
            // playback lets adjoining first segments separate even if
            // their closest points lie right beside the two follicles.
            // Roots at the ponytail elastic have more freedom to slide.
            const float root=passes>20 ? .057f : std::max(elastic[k],.0029f);
            w[i]=i==r.begin ? root : sat(.5f*(i-r.begin));
            if(i>r.begin)l[i]=(target[i]-target[i-1]).norm();
        }
    }
    vector<Contact> pairs;
    pairs.reserve(2*n);
    {
        Broad bins(n);
        for(int k=0;k<strands;k++)
            for(int i=cuts[k].begin;i<cuts[k].end-1;i++)bins.insert(i,x,radius,id.data(),pairs);
    }
    metrics[0]=pairs.size();
    for(auto c:pairs){
        Candidate pair(c.i,c.j,x,radius);
        if(pair.distance()<-.000001f){
            ++metrics[1];
            metrics[2]=std::max(metrics[2],double(-pair.distance()));
        }
    }
    for(int it=0;it<passes;++it){
        if(it && it<(passes*2+1)/3){
            for(int k=0;k<strands;k++){
                auto a=cuts[k];
                for(int i=a.begin+1;i<a.end;i++){
                    length(x[i-1],x[i],l[i],w[i-1],w[i],.386f);
                    if(i+1<a.end) {
                        V mean=((x[i-1]-target[i-1])+(x[i+1]-target[i+1]))*.5f;
                        x[i]=blend(x[i],target[i]+mean,.135f);
                    }
                }
            }
        }
        for(int k=0;k<int(pairs.size());k++){
            auto ab=pairs[it%2?k:int(pairs.size())-1-k];
            Candidate c(ab.i,ab.j,x,radius);
            c.solve(x,w.data(),c.limit*1.047f+.000002f);
        }
        for(int i=0;i<n;i++){
            V d=x[i]-target[i];
            if(d.sq()>.000598f*.000598f)x[i]=target[i]+d.bound(.000598f);
        }
    }
    // Project the residual network. Re-bin after guide motion and once
    // more for the audit. A pair of initially separated segments can be
    // pushed together by a third, especially around the ponytail elastic.
    const auto discover=[&](){
        pairs.clear();
        Broad bins(n);
        for(int k=0;k<strands;k++)
            for(int i=cuts[k].begin;i<cuts[k].end-1;i++)bins.insert(i,x,radius,id.data(),pairs);
    };
    // Resolve the final few microns locally. Unlike a fixed list of
    // contacts, this adjacency is invalidated for all four endpoints of
    // every corrected pair. A move that resolves A-B can wake C-B up.
    const auto close=[&](int iterations){
        vector<int> heads(n,-1),next(4*pairs.size()),active,dirty;
        vector<unsigned char> mark(pairs.size(),0);
        const auto edge=[&](int v,int entry) {
            next[entry]=heads[v];heads[v]=entry;
        };
        const auto wake=[&](int v){
            for(int k=heads[v];k>=0;k=next[k]){
                int i=k/4;
                if(!mark[i]){mark[i]=1;dirty.push_back(i);}
            }
        };
        for(int k=0;k<int(pairs.size());k++){
            auto q=pairs[k];
            edge(q.i,4*k);edge(q.i+1,4*k+1);edge(q.j,4*k+2);edge(q.j+1,4*k+3);
            Candidate c(q.i,q.j,x,radius);
            if(c.distance() < .0000003f)active.push_back(k);
        }
        for (int it=0;it<iterations && !active.empty();it++) {
            dirty.clear();
            for(auto k:active)mark[k]=0;
            if(it&1)std::reverse(active.begin(),active.end());
            for(int k:active){
                auto q=pairs[k];
                Candidate c(q.i,q.j,x,radius);
                if(c.distance()>=.00000022f)continue;
                c.solve(x,w.data(),c.limit+.00000069f);
                wake(q.i);wake(q.i+1);wake(q.j);wake(q.j+1);
            }
            active.swap(dirty);
        }
    };
    close(28);
    discover();
    close(1248);
    for(int i=0;i<n;i++){
        V d=x[i]-target[i];
        const float lim= w[i]<.1f ? .00019f : .00108f;
        if(d.sq()>lim*lim)x[i]=target[i]+d.bound(lim);
    }
    discover();
    metrics[8]=double(pairs.size());
    for(auto ab:pairs){
        Candidate c(ab.i,ab.j,x,radius);
        float gap=c.distance();
        if(gap<-.000001f){
            ++metrics[3];
            metrics[4]=std::max(metrics[4],double(-gap));
            if(gap<-.00005f)++metrics[5];
            if(gap<-.0001f)++metrics[6];
        }
    }
    for(int i=0;i<n;i++)metrics[7]=std::max(metrics[7],double((x[i]-target[i]).norm()));
}
