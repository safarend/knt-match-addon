#include <iostream>
#include "knt_descriptor.hpp"
int main() {
    std::vector<knt::Point> a{{0,0},{4,0},{1,2},{6,3},{7,-1},{3,7},{-2,5},{9,8},{-4,-3}};
    std::vector<knt::Point> b;
    for(auto p:a) b.push_back({1.3*p.x+20,1.3*p.y-4});
    auto da=knt::describe(a,{{0,1,2}},5);
    auto db=knt::describe(b,{{0,1,2}},5);
    std::cout<<knt::score(da,db)<<"\n";
    return knt::score(da,db)<1e-10 ? 0 : 1;
}
