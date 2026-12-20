// Use the production segment BVH and rebuild on the actual pose after
// relaxation. Repeat sweeps over the active subset rather than repeatedly
// iterating all the well separated pairs on a large head.
#include "../native/contacts.cpp"
static float error(V *p,int i,int j,float gap){
    V u=p[i+1]-p[i],v=p[j+1]-p[j],d=p[i]-p[j];
    double a=u.norm2()+1e-20,b=u.dot(v),c=v.norm2()+1e-20,e=u.dot(d),f=v.dot(d);
    double det=a*c-b*b;
    float s=det>1e-7*a*c?clamp((b*f-c*e)/det):0.f;
    float t=(f+b*s)/c;
    if(t<0||t>1){t=clamp(t);s=clamp((b*t-e)/a);}
    return gap-std::sqrt((d+u*s-v*t).norm2());
}
extern "C" void project(Neighbours* grid,V* p,const float *w,double* counts,int bind){
    auto& r=grid->radii;
    std::vector<std::pair<int,int>> active;
    const float clearance = bind?.000015f:.000006f;
    for(auto [i,j]:grid->close){
        float gap=r[i]+r[j];
        if(error(p,i,j,gap)>-.00005f)active.emplace_back(i,j);
    }
    // With all roots mobile in the fitting pass, neighbouring follicles
    // can separate. During the shot roots remain tethered to their base.
    for(int batch=0;batch<5;batch++){
        int n=0;
        for(int rep=0;rep<(bind?13:6);rep++){
            int current=0;
            for(auto [i,j]:active)
                current+=separate(p,w,i,j,r[i]+r[j]+clearance);
            n+=current;
            if(!current)break;
        }
        counts[batch]=n;
        if(!n)break;
        if(batch==1||batch==3){
            active.clear();
            for(auto [i,j]:grid->close)
                if(error(p,i,j,r[i]+r[j])>-.000022f)active.emplace_back(i,j);
        }
    }
}
// A few root patches have too many candidate guides for their available
// cross-section. Choose a maximal set of compatible curves at bind only.
// Prefer the established dynamic groom to extra decorative wisps.
extern "C" void comb(Neighbours* grid,V* p,int original,int* drop){
    auto& r=grid->radii;
    int n=int(grid->pose.size()/11);
    std::vector<std::vector<int>> adjacent(n);
    for(auto [i,j]:grid->close){
        float d=error(p,i,j,r[i]+r[j]);
        if(d<=.000009f)continue;
        if(i/11==j/11){drop[i/11]=1;continue;}
        adjacent[i/11].push_back(j/11);
        adjacent[j/11].push_back(i/11);
    }
    std::vector<int> rank;
    for(int i=0;i<n;i++)if(!drop[i]&&!adjacent[i].empty())rank.push_back(i);
    std::stable_sort(rank.begin(),rank.end(),[&](int i,int j){
        if((i<original)!=(j<original))return i<original;
        return adjacent[i].size()<adjacent[j].size();
    });
    for(int i:rank)if(!drop[i])for(int j:adjacent[i])drop[j]=1;
}
