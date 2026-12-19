#include "contact.cpp"
#include <cassert>
#include <iostream>
int main(){
    V strand[22];float w[22],r[22];
    for(int i=0;i<11;i++){
        strand[i]={(i-5.5f)*.01f,0,0};
        strand[11+i]={0,(i-5.5f)*.01f,.00002f};
        w[i]=w[i+11]=i?1:0;r[i]=r[i+11]=.0002f;
    }
    V root=strand[0];double contacts[3]={};
    fibers(22,strand,w,r,3,contacts);
    assert(contacts[0]==1 && (strand[0]-root).norm2()==0);
    assert(strand[16].z-strand[5].z>.00038f);
    V p[]={{0,0,0},{.1f,0,0},{0,.1f,0},{.02f,.02f,.00001f},
           {.03f,-.01f,.0002f},{.03f,.01f,.0002f}};
    int part[]={0,0,0,1,1,2};
    float weight[]={0,0,0,1,1,1};
    Projector solver{p,weight,part};
    assert(!solver.vt(0,{0,1,2}));
    assert(solver.vt(3,{0,1,2}) && p[3].z>.001f);
    assert(solver.ee({0,1},{4,5}) && p[4].z>.001f);
    assert(p[0].norm2()==0 && p[1].z==0 && p[2].z==0);
    std::cout<<"crossing hairs, locked roots, vertex-face, edge-edge and fixed pins passed\n";
}
