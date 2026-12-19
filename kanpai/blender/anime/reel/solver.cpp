// World-space secondary dynamics. SI units. No Blender calls from this module.
#include <vector>
#include <cmath>
#include <algorithm>
#include <cstdint>

struct V {
    float x,y,z;
    V operator+(V b) const { return {x+b.x,y+b.y,z+b.z}; }
    V operator-(V b) const { return {x-b.x,y-b.y,z-b.z}; }
    V operator*(float s) const { return {x*s,y*s,z*s}; }
    float dot(V b) const { return x*b.x+y*b.y+z*b.z; }
    float norm2() const { return dot(*this); }
};
float clamp(float s){return std::clamp(s,0.f,1.f);}
V bound(V v,float limit){
    float q=v.norm2();
    return q>limit*limit?v*(limit/std::sqrt(q)):v;
}

// Each entry is a segment, or a single fabric particle. Hash cells are
// conservative bounds. A stamp avoids double corrections across adjacent cells.
struct Cells {
    struct Item{int id,next;};
    std::vector<Item> entries;
    std::vector<int> head,seen;
    float inv;
    Cells(int n,float size):head(1<<16,-1),seen(n,-1),inv(1/size){entries.reserve(n*6);}
    void clear(){
        std::fill(head.begin(),head.end(),-1);
        std::fill(seen.begin(),seen.end(),-1);
        entries.clear();
    }
    template<class Test> void insert(int i,V a,V b,float pad,Test test){
        int x0=floor((std::min(a.x,b.x)-pad)*inv),x1=floor((std::max(a.x,b.x)+pad)*inv);
        int y0=floor((std::min(a.y,b.y)-pad)*inv),y1=floor((std::max(a.y,b.y)+pad)*inv);
        int z0=floor((std::min(a.z,b.z)-pad)*inv),z1=floor((std::max(a.z,b.z)+pad)*inv);
        for(int x=x0;x<=x1;x++)for(int y=y0;y<=y1;y++)for(int z=z0;z<=z1;z++){
            int h=((x*73856093u)^(y*19349663u)^(z*83492791u))&65535;
            for(int k=head[h];k>=0;k=entries[k].next){
                int j=entries[k].id;
                if(i!=j && seen[j]!=i){seen[j]=i;test(j);}
            }
            entries.push_back({i,head[h]});head[h]=int(entries.size())-1;
        }
    }
};
// Closest points of finite, possibly parallel segments, including end caps.
bool separate(V *p,const float *w,int i,int j,float gap){
    V u=p[i+1]-p[i],v=p[j+1]-p[j],r=p[i]-p[j];
    float a=u.norm2()+1e-15f,b=u.dot(v),c=v.norm2()+1e-15f,d=u.dot(r),e=v.dot(r);
    float det=a*c-b*b;
    float s=det>1e-7f*a*c?clamp((b*e-c*d)/det):0.f;
    float t=(e+b*s)/c;
    if(t<0||t>1){t=clamp(t);s=clamp((b*t-d)/a);}
    V n=r+u*s-v*t;
    if(n.norm2()>=gap*gap)return false;
    float m=w[i]*(1-s)*(1-s)+w[i+1]*s*s+w[j]*(1-t)*(1-t)+w[j+1]*t*t;
    if(m<1e-5f)return false;
    if(n.norm2()<1e-18f){
        n={u.y*v.z-u.z*v.y,u.z*v.x-u.x*v.z,u.x*v.y-u.y*v.x};
        if(n.norm2()<1e-20f)n={1,0,0};
        n=n*(1e-8f/std::sqrt(n.norm2()));
    }
    n=bound(n*((gap/std::sqrt(n.norm2())-1)*.82f/m),gap*2);
    p[i]=p[i]+n*(w[i]*(1-s)); p[i+1]=p[i+1]+n*(w[i+1]*s);
    p[j]=p[j]-n*(w[j]*(1-t)); p[j+1]=p[j+1]-n*(w[j+1]*t);
    return true;
}
struct Edge {int i,j;float k;};
// stride > 0: rods, stride == 0: cloth. paired[i] maps a shell to its lining.
// metrics: segment, inter-panel, layer, body contact projections and max displacement.
extern "C" void solve(int frames,int n,int stride,const V* goal,V* out,const float* w,
                     const int* part,const int* paired,const V* normal,int ne,
                     const Edge* edges,float wind,double* metrics){
    bool hair=stride>0;
    int steps=hair?2:3;
    float dt=.04f/steps;
    std::vector<V> p(goal,goal+n),last=p,target(n);
    std::vector<float> rest(ne);
    Cells grid(n,hair?.012f:.016f);
    for(int f=0;f<frames;f++){
        const V* next=goal+n*f;const V* prev=goal+n*std::max(f-1,0);
        for(int sub=0;sub<steps;sub++){
            float t=float(sub+1)/steps;
            for(int i=0;i<n;i++){
                target[i]=prev[i]+(next[i]-prev[i])*t;
                V v=(p[i]-last[i])*(hair?.77f:.85f);
                last[i]=p[i];
                V acc={wind*(.75f+.25f*std::sin(4*(f+t)*.04f)),0,-9.81f};
                V pred=p[i]+v+acc*(dt*dt);
                float follow=hair?.60f:.79f;
                p[i]=target[i]+bound((pred-target[i])*follow,hair?.007f:.019f)*w[i];
            }
            for(int k=0;k<ne;k++){
                Edge e=edges[k];rest[k]=std::sqrt((target[e.i]-target[e.j]).norm2());
            }
            for(int it=0;it<3;it++){
                for(int k=0;k<ne;k++){
                    Edge e=edges[k];int i=e.i,j=e.j;
                    V d=p[j]-p[i];
                    float sum=w[i]+w[j];if(sum<1e-5f)continue;
                    V dp=d*((1-rest[k]/std::sqrt(d.norm2()+1e-16f))*e.k/sum);
                    p[i]=p[i]+dp*w[i];p[j]=p[j]-dp*w[j];
                }
                if(hair && it<2)continue;
                grid.clear();
                if(hair){
                    for(int i=0;i<n;i++){
                        if((i+1)%stride==0)continue;
                        grid.insert(i,p[i],p[i+1],.00049f,[&](int j){
                            if(i/stride!=j/stride && separate(p.data(),w,i,j,.00096f))metrics[0]++;
                        });
                    }
                }else{
                    for(int i=0;i<n;i++){
                        grid.insert(i,p[i],p[i],.003f,[&](int j){
                            if(part[i]==part[j] || paired[i]==j || paired[j]==i)return;
                            V d=p[i]-p[j];float q=d.norm2();
                            if(q>=.006f*.006f||q<1e-15f)return;
                            // Ignore sewn-in contacts, including the armhole.
                            if((target[i]-target[j]).norm2()<.003f*.003f)return;
                            V dx=d*((.006f/std::sqrt(q)-1)*.71f/(w[i]+w[j]+1e-6f));
                            p[i]=p[i]+dx*w[i];p[j]=p[j]-dx*w[j];metrics[1]++;
                        });
                    }
                    for(int i=0;i<n;i++){
                        int j=paired[i];if(j<0)continue;
                        V axis=normal[n*f+i];
                        float depth=.005f-(p[i]-p[j]).dot(axis);
                        if(depth>0){
                            V dx=axis*(depth/(w[i]+w[j]+1e-6f));
                            p[i]=p[i]+dx*w[i];p[j]=p[j]-dx*w[j];metrics[2]++;
                        }
                        float body=(p[j]-target[j]).dot(axis);
                        if(body<-.0018f){p[j]=p[j]-axis*(body+.0018f);metrics[3]++;}
                    }
                }
            }
        }
        for(int i=0;i<n;i++){
            out[f*n+i]=p[i];metrics[4]=std::max(metrics[4],double(std::sqrt((p[i]-next[i]).norm2())));
        }
    }
}
