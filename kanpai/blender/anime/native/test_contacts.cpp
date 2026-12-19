#include "contacts.cpp"
#include <cassert>
#include <iostream>

int main() {
    // The strands are separate at bind. The moving strand sweeps into
    // the padded neighbourhood while both follicles remain pinned.
    V p[22];
    float r[22], w[22];
    for (int i=0; i<11; ++i) {
        p[i]={(i-5.5f)*.01f,0,0};
        p[i+11]={0,(i-5.5f)*.01f,.0005f};
        r[i]=r[i+11]=.00015f;
        w[i]=w[i+11]=i ? 1 : 0;
    }
    auto *cache=allocate(22,p,r);
    V roots[]={p[0],p[11]};
    double empty[5]={}, before[3]={}, after[3]={}, corrections[5]={};
    update(cache,p,w,5,empty);
    for(double n : empty) assert(n==0);
    p[16].z=p[17].z=.00002f;
    remaining(22,p,r,before);
    assert(before[0]==1 && before[1]==1);
    update(cache,p,w,5,corrections);
    remaining(22,p,r,after);
    assert(corrections[0]==1 && after[0]==0 && after[2]<.001);
    assert((p[0]-roots[0]).norm2()==0 && (p[11]-roots[1]).norm2()==0);
    release(cache);
    std::cout<<"padded neighbours, moving crossing, root pins and final BVH passed\n";
}
