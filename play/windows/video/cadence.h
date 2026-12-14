#pragma once
#include <algorithm>
#include <chrono>
#include <cmath>

// Pace the output only. Never advance or rescale the game's clock.
struct Cadence {
    int target = 60;
    int slots = 0;
    int index = 0;
    double remainder = 0;
    void clear() { slots=index=0; remainder=0; }
    explicit Cadence(int fps=60) {
        if (fps==0 || fps==30 || fps==45 || fps==90 || fps==120) target=fps;
    }
    std::chrono::nanoseconds period() const {
        return std::chrono::nanoseconds(target ? (1000000000LL+target/2)/target : 0);
    }
    bool select(char key) {
        int fps;
        switch (key) {
            case 'd': fps=30; break;
            case 'e': fps=45; break;
            case 'a': fps=60; break;
            case 'b': fps=90; break;
            case 'c': fps=120; break;
            case 'u': fps=0; break;
            default: return false;
        }
        if (fps!=target) {
            target=fps;
            clear();
        }
        return true;
    }
    // Five slots are needed for 24 -> 120. Allow one more for uneven
    // delivery (e.g. alternating 33 ms and 50 ms on a 60 Hz desktop).
    static constexpr int maxSlots=6;
    // Preserve fractional cadence (e.g. 60 -> 90). Skip interpolation on
    // discontinuities. If captures were queued, use their average interval.
    void plan(bool interpolate,double seconds,unsigned arrivals=1) {
        index=0;
        if (!interpolate || seconds<=0 || seconds>=.125) {
            slots=1;
            remainder=0;
        } else {
            // Uncapped has no presentation clock. For slower sources give
            // each pair as many phases as the highest preset. For faster
            // sources keep at least a midpoint instead of imposing a ceiling.
            const int minimum=target ? 1 : 2;
            const double interval=seconds/std::max(1u,arrivals);
            const double desired=std::clamp(interval*(target ? target : 120),
                                            double(minimum),double(maxSlots));
            slots=std::clamp(int(std::round(desired+remainder)),minimum,maxSlots);
            remainder=std::clamp(remainder+desired-slots,-.5,.5);
        }
    }
    bool pending() const { return index<slots; }
    float next() { return float(++index)/slots; }
    void skipLate() { if (pending()) index=slots-1; }
};

// When the renderer misses its budget, bypass optical flow immediately.
// Require a steady interval before enabling interpolation again.
struct LatencyGuard {
    double resumeAt=0;
    unsigned skips=0;
    void overload(double now) {
        resumeAt=now+1.5;
        ++skips;
    }
    bool allow(double now) const { return now>=resumeAt; }
};

// An idle loading picture can have very few changes. Only fall back when
// the renderer itself also spends most of two consecutive windows busy.
struct RenderBudget {
    unsigned strikes=0;
    bool exceeded(double busy,double output) {
        strikes=busy>.62 && output<20. ? strikes+1 : 0;
        return strikes>=2;
    }
};
