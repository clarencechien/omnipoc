// Two-layer position based cloth. All lengths in metres, in the moving rig frame.
// Each cut owns its edge vertices. Paired notches are sewn once per projection.
#include <algorithm>
#include <cmath>
#include <vector>

struct V {
    double x, y, z;
    V operator+(V b) const { return {x+b.x, y+b.y, z+b.z}; }
    V operator-(V b) const { return {x-b.x, y-b.y, z-b.z}; }
    V operator*(double s) const { return {s*x,s*y,s*z}; }
    double dot(V b) const { return x*b.x+y*b.y+z*b.z; }
    double length() const { return std::sqrt(dot(*this)); }
    V limit(double r) const { double l=length(); return l>r ? (*this)*(r/l) : *this; }
};
struct Link { double a,b,rest,stiffness; };
struct Seam { int a,b; };
constexpr int sub=4;
extern "C" void solve(int frames, int n, int m, int pairs, double rate, const Link *edges,
                      const Seam *seams, const double *travel, const V *skin, const V *norm,
                      V *out, double *stats) {
    const double dt=1/(rate*sub);
    std::vector<V> x(out,out+2*n), v(2*n), prev, goal(2*n), old= x, body(n), dir(n);
    // Work on both layers simultaneously. Targets are only guides, never rest lengths.
    for (int frame=0; frame<frames; ++frame) {
        const int k=frame*n, h=std::max(0,k-n);
        for (int step=frame==0?-8:0; step<sub; ++step) {
            double t=(step+1.)/sub;
            prev=x;
            for (int i=0; i<n; ++i) {
                body[i]=skin[h+i]*(1-t)+skin[k+i]*t;
                V d=norm[h+i]*(1-t)+norm[k+i]*t;
                dir[i]=d*(1/std::max(1e-9,d.length()));
            }
            for (int i=0; i<2*n; ++i) {
                goal[i]=old[i]*(1-t)+out[k*2+i]*t;
                x[i]=x[i]+v[i]*(dt*.90)+V{0,0,-9.81*dt*dt};
            }
            for (int it=0; it<4; ++it) {
                for (int j=0; j<m; ++j) {
                    const Link &e=edges[(it%2) ? m-1-j : j];
                    V &a=x[int(e.a)], &b=x[int(e.b)];
                    V d=b-a;
                    double l=std::max(d.length(),1e-9);
                    V corr=d*(.5*e.stiffness*(1-e.rest/l));
                    a=a+corr; b=b-corr;
                }
                for (int i=0; i<2*n; ++i) {
                    double r=travel[i%n]*(i<n?.6:1.);
                    x[i]=goal[i]+((x[i]-goal[i])*.905).limit(r);
                }
                for (int j=0; j<pairs; ++j) {
                    int a=seams[j].a,b=seams[j].b;
                    x[a]=x[b]=(x[a]+x[b])*.5;
                    x[a+n]=x[b+n]=(x[a+n]+x[b+n])*.5;
                }
                for (int i=0; i<n; ++i) {
                    V &a=x[i], &b=x[i+n], d=dir[i];
                    double compression=.0026-(b-a).dot(d);
                    if (compression>0) {
                        // Two-way normal response plus capped tangential slip.
                        V slip=(b-prev[i+n])-(a-prev[i]);
                        V shear=(slip-d*slip.dot(d)).limit(.32*compression);
                        V push=d*compression-shear;
                        a=a-push*.38; b=b+push*.62;
                        stats[0]+=1;
                    }
                    a=a+d*std::max(0.,.0018-(a-body[i]).dot(d));
                    b=b+d*std::max(0.,.0026-(b-a).dot(d));
                }
            }
            for (int i=0; i<2*n; ++i) v[i]=((x[i]-prev[i])*(1/dt)).limit(3.6);
        }
        std::copy_n(out+2*k,2*n,old.begin());
        std::copy(x.begin(),x.end(),out+2*k);
    }
}
