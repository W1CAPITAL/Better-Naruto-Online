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
        if (fps==0 || fps==90 || fps==120) target=fps;
    }
    std::chrono::nanoseconds period() const {
        return std::chrono::nanoseconds(target ? (1000000000LL+target/2)/target : 0);
    }
    bool select(char key) {
        int fps;
        switch (key) {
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
    // One to four presentations per pair, including the new source frame.
    // Preserve fractional cadence (e.g. 60 -> 90). Skip interpolation on
    // discontinuities. If captures were queued, use their average interval.
    void plan(bool interpolate,double seconds,unsigned arrivals=1) {
        index=0;
        if (!interpolate || seconds<=0 || seconds>=.125) {
            slots=1;
            remainder=0;
        } else if (!target) {
            slots=2; // no presentation timer; one midpoint per pair
        } else {
            double desired=std::clamp(seconds*target/std::max(1u,arrivals),1.,4.);
            slots=std::clamp(int(std::round(desired+remainder)),1,4);
            remainder=std::clamp(remainder+desired-slots,-.5,.5);
        }
    }
    bool pending() const { return index<slots; }
    float next() { return float(++index)/slots; }
    void skipLate() { if (pending()) index=slots-1; }
};
