#include "quality_budget.h"
#include <cassert>
#include <limits>
int main() {
    QualityBudget q;
    assert(!q.reduced);
    assert(!q.observe(.03)); // idle image: no degradation
    assert(!q.observe(.82)); // transient spike
    assert(!q.observe(.5)); // clears consecutive overload
    assert(!q.observe(.82));
    assert(q.observe(.85) && q.reduced);
    for (int i=0;i<3;++i) assert(!q.observe(.30) && q.reduced);
    assert(!q.observe(.70) && q.reduced); // interrupts recovery
    for (int i=0;i<3;++i) assert(!q.observe(.30) && q.reduced);
    assert(q.observe(.30) && !q.reduced);
    assert(q.observe(.99) && q.reduced); // immediate emergency
    assert(!q.observe(std::numeric_limits<double>::quiet_NaN()) && q.reduced);
    assert(!q.observe(-.1) && q.reduced);
    q = {};
    assert(!q.reduced && !q.observe(.81));
}
