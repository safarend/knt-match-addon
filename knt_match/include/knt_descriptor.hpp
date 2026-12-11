// K-NT descriptor/scorer adapter. New implementation; MIT, see LICENSE.
// C++14, standard library only. Keep your existing triangle enumeration and RANSAC.
#ifndef KNT_DESCRIPTOR_HPP
#define KNT_DESCRIPTOR_HPP
#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <stdexcept>
#include <vector>
namespace knt {
struct Point { double x, y; };
struct Descriptor {
    std::array<std::size_t,3> vertices;
    std::array<double,2> ratios;
    std::vector<double> neighbors;
};
inline double distance(Point a, Point b) { return std::hypot(a.x-b.x, a.y-b.y); }
inline bool use_neighbors(std::size_t n, std::size_t m, std::size_t k=5) {
    // Strict threshold from thesis p.123; n=5 requires >=9 points in each list.
    return n>3 && m>3 && n-3>k && m-3>k;
}
inline Descriptor describe(const std::vector<Point>& p, std::array<std::size_t,3> ids,
                           std::size_t k=5, double tol=1e-10) {
    if (p.size()<3 || k>p.size()-3 || !(tol>0) || !std::isfinite(tol))
        throw std::invalid_argument("invalid point count, neighbour count or tolerance");
    for (const auto& q:p) if (!std::isfinite(q.x)||!std::isfinite(q.y))
        throw std::invalid_argument("nonfinite point");
    for (auto i:ids) if (i>=p.size()) throw std::out_of_range("triangle index");
    if(ids[0]==ids[1]||ids[0]==ids[2]||ids[1]==ids[2])
        throw std::invalid_argument("repeated triangle index");
    std::array<double,3> opposite{{distance(p[ids[1]],p[ids[2]]),
        distance(p[ids[2]],p[ids[0]]),distance(p[ids[0]],p[ids[1]])}};
    std::array<std::size_t,3> order{{0,1,2}};
    std::stable_sort(order.begin(),order.end(),[&](std::size_t i,std::size_t j){return opposite[i]>opposite[j];});
    const double a=opposite[order[0]], b=opposite[order[1]], c=opposite[order[2]];
    const auto u=p[ids[0]],v=p[ids[1]],z=p[ids[2]];
    const double area=std::abs((v.x-u.x)*(z.y-u.y)-(v.y-u.y)*(z.x-u.x));
    if(!(a>0)||area<=tol*a*a||a-b<=tol*a||b-c<=tol*a)
        throw std::invalid_argument("degenerate or tied-side triangle");
    Descriptor result;
    result.vertices={{ids[order[1]],ids[order[0]],ids[order[2]]}};
    result.ratios={{b/a,c/a}};
    for(std::size_t i=0;i<p.size();++i)
        if(i!=ids[0]&&i!=ids[1]&&i!=ids[2])
            result.neighbors.push_back(distance(p[result.vertices[0]],p[i])/a);
    std::sort(result.neighbors.begin(),result.neighbors.end());
    result.neighbors.resize(k);
    return result;
}
inline double score(const Descriptor& a,const Descriptor& b,double weight=0.1) {
    if(a.neighbors.size()!=b.neighbors.size() || !std::isfinite(weight) || weight<0)
        throw std::invalid_argument("incompatible descriptors or invalid weight");
    for(auto v:a.ratios) if(!std::isfinite(v)) throw std::invalid_argument("nonfinite ratio");
    for(auto v:b.ratios) if(!std::isfinite(v)) throw std::invalid_argument("nonfinite ratio");
    double total=std::hypot(a.ratios[0]-b.ratios[0],a.ratios[1]-b.ratios[1]);
    for(std::size_t i=0;i<a.neighbors.size();++i) {
        if(!std::isfinite(a.neighbors[i])||!std::isfinite(b.neighbors[i]))
            throw std::invalid_argument("nonfinite neighbour");
        total+=weight*std::abs(a.neighbors[i]-b.neighbors[i]);
    }
    return total;
}
} // namespace knt
#endif
