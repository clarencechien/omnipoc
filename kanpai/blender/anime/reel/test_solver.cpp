// Fast regression tests for solver primitives; run without Blender.
#include "solver.cpp"
#include <cassert>
#include <iostream>

int main() {
    // Interior/interior contact with well-separated endpoints. A vertex-only
    // test cannot detect these two locks passing through each other.
    V crossing[]={{-.01,0,0},{.01,0,0},{0,-.01,.0001},{0,.01,.0001}};
    const float movable[]={0,1,0,1};
    for(int j=0;j<8;j++)separate(crossing,movable,0,2,.00096f);
    assert(crossing[0].z==0 && crossing[2].z==.0001f);
    assert((crossing[3].z+crossing[2].z-crossing[1].z)*.5f>.00094f);
    V ends[]={{0,0,0},{.01,0,0},{.0102,0,0},{.02,0,0}};
    float free[]={1,1,1,1};
    assert(separate(ends,free,0,2,.001f));
    assert(ends[2].x-ends[1].x>.0008f);
    assert(!separate(ends,free,0,2,.0005f));
    // Broad-phase results should be unique even at a cell boundary.
    Cells grid(2,.012f);
    grid.insert(0,crossing[0],crossing[1],.001f,[](int){assert(false);});
    int tests=0;
    grid.insert(1,crossing[2],crossing[3],.001f,[&](int j){assert(j==0);tests++;});
    assert(tests==1);

    // Compressed seam sample between the coat and its own lining.
    V target[]={{0,0,.002f},{.02f,0,.002f},{0,0,0},{.02f,0,0}};
    V output[4],axes[]={{0,0,1},{0,0,1},{},{}};
    int panels[]={0,0,1,1},pair[]={2,3,-1,-1};
    Edge edges[]={{0,1,.86f},{2,3,.86f}};
    double counts[5]={};
    solve(1,4,0,target,output,free,panels,pair,axes,2,edges,0,counts);
    assert(counts[2]>0 && counts[3]>0);
    for(int i=0;i<2;i++){
        assert(output[2+i].z>=-.001801f);
        assert(output[i].z-output[2+i].z>.004f);
    }
    std::cout<<"Capsules, grid, layer ordering and inner support passed.\n";
}
