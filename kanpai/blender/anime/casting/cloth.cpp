// Two-way cloth transport on the flat drafts. SI units.
// XPBD distance projection from Macklin, Mueller & Chentanez (2016).
// The C ABI lets the exact same solver run inside Blender and offline.
#include <algorithm>
#include <cmath>
#include <vector>
#include <cstdint>
#include <utility>

namespace cloth {
using std::vector;
struct V {
    float x=0, y=0, z=0;
    V operator+(V b) const {return {x+b.x,y+b.y,z+b.z};}
    V operator-(V b) const {return {x-b.x,y-b.y,z-b.z};}
    V operator*(float f) const {return {x*f,y*f,z*f};}
    V& operator+=(V b) {return *this=*this+b;}
    V& operator-=(V b) {return *this=*this-b;}
    float dot(V b) const {return x*b.x+y*b.y+z*b.z;}
    float sq() const {return dot(*this);}
    V limit(float r) const {
        const float l=sq();
        return l>r*r ? *this*(r/std::sqrt(l)) : *this;
    }
    V unit() const {return *this*(1/std::sqrt(std::max(1.e-19f,sq())));}
};
inline V mix(V a,V b,float t){return a+(b-a)*t;}
struct Stitch {int a,b;};
struct Fabric {float travel, allowance, clearance, anchor, massInv;};
struct Link { int a,b; float len,compliance,lambda; };
struct Capsule {V a;float ra; V b;float rb;};
struct SkinHit {int p; V n; float gap;};
struct Contact {int a,b;float radius;};
static_assert(sizeof(Capsule)==8*sizeof(float));

// Neighbour search for non-adjacent points of different (or folded)
// panels. Sewn/coincident rest positions do not repel one another.
struct Hash {
    static constexpr int size=32768;
    vector<int> head,next;
    Hash(int n):head(size),next(n){}
    static unsigned key(int x,int y,int z) {
        return (unsigned(x)*73856093u ^ unsigned(y)*19349663u ^ unsigned(z)*83492791u)&(size-1);
    }
    void collect(int n, const V* x,const V* rest,const Fabric* c,vector<Contact>& out){
        out.clear();
        std::fill(head.begin(),head.end(),-1);
        constexpr float scale=1/.018f;
        for(int i=0;i<n;++i) {
            const V v=x[i]*scale;
            int a=int(std::floor(v.x)), b=int(std::floor(v.y)), d=int(std::floor(v.z));
            for(int u=a-1;u<=a+1;u++)for(int k=b-1;k<=b+1;k++)for(int j=d-1;j<=d+1;j++)
                for(int l=head[key(u,k,j)];l>=0;l=next[l]) {
                    if((x[l]-x[i]).sq()>.0179f*.0179f || (rest[l]-rest[i]).sq()<.012f*.012f) continue;
                    out.push_back({i,l,std::min(.0105f,c[i].allowance+c[l].allowance+.0024f)});
                }
            unsigned h=key(a,b,d);
            next[i]=head[h]; head[h]=i;
        }
    }
};
inline void seam(V* x,const Stitch* ab,int count) {
    for(int k=0;k<count;k++) {
        V &a=x[ab[k].a], &b=x[ab[k].b];
        a=b=(a+b)*.5f;
    }
}
// Narrow phase against posed, variable-radius capsules. Do not force an
// ornamental fold outward by more than its available ease at the stitch.
void obstacles(int n,const Fabric* mat,const V* anchor,int m,const Capsule* cols,vector<SkinHit>& out) {
    out.clear();
    for(int k=0;k<m;k++){
        Capsule c=cols[k];
        V mid=(c.a+c.b)*.5f, ray=c.b-c.a;
        float maxDist=.5f*std::sqrt(ray.sq())+std::max(c.ra,c.rb)+.066f;
        V axis=ray*(1/std::max(1.e-11f,ray.sq()));
        for(int i=0;i<n;i++){
            V u=anchor[i];
            if((u-mid).sq()>maxDist*maxDist || mat[i].travel<=.00004f)continue;
            float t=std::clamp((u-c.a).dot(axis),0.f,1.f);
            V normal=u-mix(c.a,c.b,t);
            float r=c.ra+t*(c.rb-c.ra)+.0016f;
            if(normal.sq()>(r+mat[i].travel)*(r+mat[i].travel)) continue;
            V dir=normal.unit();
            float depth=r-normal.dot(dir);
            out.push_back({i,dir,std::min(.71f*mat[i].travel,depth)});
        }
    }
}
} // namespace cloth

using namespace cloth;
extern "C" void tailor(
    int frames,int n,int numEdges,int numStitches,int m,float rate,int sub,int passes,
    const Stitch* ends,const float* restLen,const float* compliance,const Stitch* stitch,
    const V* rest,const Fabric* mat,const V* poses,const V* normals,const Capsule* cols,
    V* outer,V* inner,double* counts)
{
    const float h=1/(sub*rate), invH2=1/(h*h);
    vector<Link> springs;
    // Lining can shear more than the shell and carries slightly less ease.
    for(int layer=0;layer<2;layer++)for(int k=0;k<numEdges;k++) {
        springs.push_back({ends[k].a+layer*n,ends[k].b+layer*n,restLen[k]*(layer?.991f:1.f),
            compliance[k]*(layer?1.52f:1.f)*invH2,0});
    }
    Hash spatial(n);
    vector<Contact> contacts;
    vector<SkinHit> hits;
    vector<V> x(2*n),v(2*n),old,guide(2*n),delta(2*n),dir(n),floor(n),lag(2*n);
    vector<float> inv(2*n),alpha(2*n),maxDist(2*n);
    for(int i=0;i<n;i++) {
        const Fabric& c=mat[i];
        x[i]=guide[i]=poses[i];
        x[i+n]=guide[i+n]=poses[i]-normals[i]*c.allowance;
        inv[i]=c.massInv;inv[i+n]=c.massInv*1.62f;
        alpha[i]=c.anchor*invH2;alpha[i+n]=alpha[i]*.81f;
        maxDist[i]=c.travel;maxDist[i+n]=c.travel*.75f;
    }
    for(int f=0;f<frames;f++){
        int a=std::max(0,f-1), k=f*n, prev=a*n;
        obstacles(n,mat,poses+k,m,cols+f*m,hits);
        for(int s=f?0:-10;s<sub;s++){
            float phase=f?float(s+1)/sub:1;
            for(int i=0;i<n;i++) {
                V current=mix(poses[prev+i],poses[k+i],phase);
                dir[i]=mix(normals[prev+i],normals[k+i],phase).unit();
                V liner=current-dir[i]*mat[i].allowance;
                floor[i]=liner-dir[i]*mat[i].clearance;
                delta[i]=current-guide[i];
                delta[i+n]=liner-guide[i+n];
                guide[i]=current;guide[i+n]=liner;
            }
            old=x;
            // Semi-implicit integration with aerodynamic drag relative to
            // the moving character. Gravity stays in the world frame.
            for(int i=0;i<n*2;i++) {
                x[i]+=v[i]*(h*.829f)+delta[i]*.158f+V{0,0,-9.80665f*h*h};
                lag[i]={};
            }
            spatial.collect(n,x.data(),rest,mat,contacts);
            for(auto& e:springs)e.lambda=0;
            for(int it=0;it<passes;it++) {
                // Alternate propagation order for vertical falls and hems.
                for(int j=0;j<int(springs.size());++j) {
                    Link& e=springs[(it&1)?springs.size()-1-j:j];
                    V d=x[e.a]-x[e.b];
                    float len=std::sqrt(std::max(1.e-16f,d.sq()));
                    float dl=(e.len-len-e.compliance*e.lambda)/(inv[e.a]+inv[e.b]+e.compliance);
                    e.lambda+=dl;
                    V step=d*(dl/len);
                    x[e.a]+=step*inv[e.a];x[e.b]-=step*inv[e.b];
                }
                // Vector-valued attachments to the tailored form.
                for(int i=0;i<2*n;i++){
                    V corr=(guide[i]-x[i]-lag[i]*alpha[i])*(1/(inv[i]+alpha[i]));
                    lag[i]+=corr; x[i]+=corr*inv[i];
                }
                for(auto pair:contacts) {
                    V axis=x[pair.a]-x[pair.b];
                    if(axis.sq()>=pair.radius*pair.radius) continue;
                    V push=(axis.unit()*pair.radius-axis)*.43f;
                    x[pair.a]+=push;x[pair.b]-=push;
                    counts[0]++;
                }
                for(auto hit:hits) {
                    int i=hit.p;
                    float d=hit.gap-hit.n.dot(x[n+i]-guide[i]);
                    if(d>0){
                        x[n+i]+=hit.n*d;
                        x[i]+=hit.n*std::max(0.f,hit.gap+.00078f-hit.n.dot(x[i]-guide[i]));
                        counts[1]++;
                    }
                }
                for(int i=0;i<n;i++) {
                    V &coat=x[i], &lining=x[i+n];
                    const V axis=dir[i];
                    // The contact manifold is the normal bundle of the
                    // matched pattern sites. Share the friction impulse.
                    float minSpace=.821f*mat[i].allowance;
                    float inter=minSpace-axis.dot(coat-lining);
                    if(inter>0) {
                        V slip=(coat-old[i])-(lining-old[i+n]);
                        V tangent=(slip-axis*axis.dot(slip)).limit(inter*.317f);
                        V move=axis*inter-tangent;
                        coat+=move*.378f;lining-=move*.622f;
                        counts[2]++;
                    }
                    lining+=axis*std::max(0.f,axis.dot(floor[i]-lining));
                    for(int j:{i,i+n}){
                        x[j]=guide[j]+(x[j]-guide[j]).limit(maxDist[j]);
                    }
                    coat+=axis*std::max(0.f,minSpace-axis.dot(coat-lining));
                }
                seam(x.data(),stitch,numStitches);
                seam(x.data()+n,stitch,numStitches);
            }
            for(int i=0;i<2*n;i++) v[i]=((x[i]-old[i])*(1/h)).limit(4.9f);
        }
        for(int i=0;i<n;i++) {
            outer[k+i]=x[i];inner[k+i]=x[i+n];
        }
    }
}

// The loose ends of the muffler share the body collision volumes but not
// the short-range attachment used by a tailored jacket. They are pinned
// only at the knot. A compliant shape tether keeps the pleat at the neck
// and gradually gives way to drag, wind pressure and gravity at the end.
extern "C" void muffler(int frames,int rows,int cols,int m,int sub,int passes,
    float seconds,const V* patterns,const V* guide,const Capsule* capsules,
    V* result,std::int64_t* stats) {
    const int part=rows*cols,n=2*part;
    const float h=seconds/sub,h2=h*h;
    vector<V> x(guide,guide+n),v(n),old(n),target(n);
    vector<float> inv(n);
    vector<Link> edges;
    auto link=[&](int i,int j,float flex) {
        float d=std::sqrt((patterns[i]-patterns[j]).sq());
        edges.push_back({i,j,d,flex/h2,0});
    };
    for (int i=0;i<n;++i) {
        int row=i%part/cols,c=i%cols;
        inv[i]=row<2?0.f:(.49f+.51f*std::min(1.f,float(row-2)/6.f));
        if (row)link(i,i-cols,2.e-7f);
        if (c)link(i,i-1,3.e-7f);
        if (row&&c){
            link(i,i-cols-1,2.1e-6f);
            link(i-1,i-cols,2.1e-6f);
        }
        if (row>1)link(i,i-2*cols,3.4e-5f);
        if (c>1)link(i,i-2,3.2e-5f);
        if (row>3)link(i,i-4*cols,.000078f);
    }
    vector<SkinHit> body;
    vector<Contact> hits;
    vector<Fabric> fabric(n,{0,.0042f,0,0,0});
    Hash hash(n);
    for(int k=0;k<frames;k++) {
        const V* prev=guide+std::max(0,k-1)*n;
        const V* next=guide+k*n;
        const Capsule* volumes=capsules+k*m;
        for(int s=k?0:-51;s<sub;s++) {
            float f=k?float(s+1)/sub:1.f,time=(k-1)*seconds+(s+1)*h;
            old=x;
            V gust{std::sin(5.11f*time),std::sin(3.63f*time),std::cos(6.4f*time)};
            for(int i=0;i<n;i++) {
                target[i]=mix(prev[i],next[i],f);
                if (!inv[i]){x[i]=target[i];continue;}
                int row=i%part/cols,c=i%cols;
                float t=float(row)/(rows-1);
                float a=6.8f*time-5.2f*t+(i/part)*1.04f;
                float pulse=std::sin(a)+.264f*std::cos(2.713f*a);
                V flow={-1.12f-.68f*gust.x,-.32f+.83f*gust.y,.27f+.69f*pulse};
                V rel=flow-v[i];
                V weft=old[c+1<cols?i+1:i]-old[c?i-1:i];
                V warp=old[row+1<rows?i+cols:i]-old[i-cols];
                V normal=V{warp.y*weft.z-warp.z*weft.y,warp.z*weft.x-warp.x*weft.z,
                    warp.x*weft.y-warp.y*weft.x}.unit();
                float pressure=rel.dot(normal);
                V accel=V{0,0,-9.80665f}+rel*3.37f+normal*(pressure*std::abs(pressure)*5.4f);
                float kAnchor=25.f+891.f*std::pow(1-t,6.f);
                accel+=(target[i]-old[i])*kAnchor;
                x[i]+=v[i]*h+accel.limit(48.f)*h2;
            }
            hash.collect(n,x.data(),patterns,fabric.data(),hits);
            // Compensate for the diagonal gap of the two grid pitches.
            // The pitch lies between 10 and 18 mm across the bias cut.
            for(auto& hit:hits) if(hit.a/part!=hit.b/part) hit.radius=.0159f;
            body.clear();
            for(int j=0;j<m;j++) {
                Capsule b=volumes[j];
                V dir=b.b-b.a;
                float norm=1.f/std::max(1.e-12f,dir.sq());
                float margin=.014f+(j>=12?.034f:.011f);
                for(int i=0;i<n;i++)if(inv[i]) {
                    float u=std::clamp((x[i]-b.a).dot(dir)*norm,0.f,1.f);
                    V p=mix(b.a,b.b,u);
                    float r=b.ra+(b.rb-b.ra)*u+margin;
                    V d=x[i]-p;
                    if(d.sq()<(r+.021f)*(r+.021f)) {
                        V nn=d.unit();
                        body.push_back({i,nn,p.dot(nn)+r});
                    }
                }
            }
            for(auto& edge:edges)edge.lambda=0;
            for(int it=0;it<passes;++it) {
                for(int j=0;j<int(edges.size());++j) {
                    Link& e=edges[(it&1)?edges.size()-1-j:j];
                    float w=inv[e.a]+inv[e.b];
                    if (!w)continue;
                    V d=x[e.a]-x[e.b];
                    float l=std::sqrt(std::max(d.sq(),1.e-15f));
                    float dl=(e.len-l-e.compliance*e.lambda)/(w+e.compliance);
                    x[e.a]+=d*(dl*inv[e.a]/l);
                    x[e.b]-=d*(dl*inv[e.b]/l);
                    e.lambda+=dl;
                }
                for(const auto& hit:hits) {
                    V d=x[hit.a]-x[hit.b];
                    float w=inv[hit.a]+inv[hit.b];
                    if(w && d.sq()<hit.radius*hit.radius) {
                        V amount=(d.unit()*hit.radius-d)*(1.f/w);
                        x[hit.a]+=amount*inv[hit.a];
                        x[hit.b]-=amount*inv[hit.b];
                        ++stats[0];
                    }
                }
                for(const auto& hit:body) {
                    float gap=hit.gap-hit.n.dot(x[hit.p]);
                    if (gap>0) {
                        x[hit.p]+=hit.n*gap;
                        ++stats[1];
                    }
                }
            }
            for(int i=0;i<n;i++)v[i]=((x[i]-old[i])*(.991f/h)).limit(4.5f);
        }
        std::copy(x.begin(),x.end(),result+k*n);
    }
}
