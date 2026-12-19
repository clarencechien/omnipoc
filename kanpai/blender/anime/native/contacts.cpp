// Strand broad phase in head space. Use a padded neighbourhood for the small,
// coherent deformations of a short groom. Rebuild between bind relaxations.
#include "../cycles/contact.cpp"
struct Neighbours {
    std::vector<V> pose;
    std::vector<float> radii;
    std::vector<std::pair<int,int>> close;
    float padding;
    void rebuild(V *p){
        std::copy(p,p+pose.size(),pose.begin());
        Tree tree;
        std::vector<float> inflated=radii;
        tree.p=p;
        tree.r=inflated.data();
        tree.items.reserve(pose.size());
        tree.nodes.reserve(pose.size());
        for(int i=0;i<int(pose.size());i++){
            if(i%11==10)continue;
            inflated[i]+=padding*.5f;
            tree.items.push_back({Box(p[i],p[i+1],inflated[i]),i});
        }
        tree.make(0,tree.items.size());tree.visit(0,0);
        close.clear();
        for(auto [i,j]:tree.contacts){
            V u=p[i+1]-p[i],v=p[j+1]-p[j],d=p[i]-p[j];
            float a=u.norm2()+1e-15f,b=u.dot(v),c=v.norm2()+1e-15f;
            float e=u.dot(d),f=v.dot(d),det=a*c-b*b;
            float s=det>1e-7f*a*c?clamp((b*f-c*e)/det):0.f;
            float t=(f+b*s)/c;
            if(t<0||t>1){t=clamp(t);s=clamp((b*t-e)/a);}
            float gap=inflated[i]+inflated[j];
            if((d+u*s-v*t).norm2()<gap*gap)close.emplace_back(i,j);
        }
    }
};
extern "C" Neighbours* allocate(int n,V* p,const float* r){
    auto* grid=new Neighbours;
    grid->pose.resize(n);
    grid->radii.resize(n);
    grid->padding=.00046f;
    for(int i=0;i<n-1;i++)grid->radii[i]=std::max(r[i],r[i+1]);
    grid->rebuild(p);
    return grid;
}
extern "C" void release(Neighbours* grid){delete grid;}
extern "C" void update(Neighbours* grid,V* p,const float* w,int steps,double* stats){
    auto& r=grid->radii;
    for(int pass=0;pass<steps;pass++){
        for(auto [i,j]:grid->close){
            if(separate(p,w,i,j,r[i]+r[j]))stats[pass]++;
        }
    }
}
