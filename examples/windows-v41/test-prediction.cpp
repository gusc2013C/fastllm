#include "devices/moe_frequency_policy.h"
#include <cassert>
#include <cstdio>

int main() {
    fastllm::MoeCacheConfig cfg;
    cfg.updateInterval = 32;
    fastllm::MoeFrequencyPolicy p({0,0,0}, {0,0}, 1, cfg);
    const int owners[] = {0,1};
    p.SetResidents(owners);
    const int key = 2;
    assert(p.PredictOne(-1).slot < 0 && p.PredictOne(3).slot < 0);
    assert(p.PredictOne(2).slot < 0);
    p.BeginStep();
    p.Observe(0, &key, 1);
    assert(p.PredictOne(key).slot < 0);
    p.EndStep();
    const float heat = p.Score(key);
    p.SetSlotAvailable(0, false);
    p.SetSlotAvailable(1, false);
    assert(p.PredictOne(key).slot < 0);
    p.SetSlotAvailable(1, true);
    p.SetCandidateEligible(key, false);
    assert(p.PredictOne(key).slot < 0);
    p.SetCandidateEligible(key, true);
    const auto a = p.PredictOne(key);
    assert(a.slot == 1 && a.key == 2);
    p.Admit(0, a);
    assert(p.Score(key) == heat && p.Slot(key)==1 && p.PredictOne(key).slot < 0);
    p.SetSlotAvailable(0, true);
    std::puts("PASS prediction, slot lease and heat invariants");
}
