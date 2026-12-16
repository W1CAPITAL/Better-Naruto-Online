#pragma once
#include <cmath>

// Adaptive budget for the independent video postprocessor, not game time.
// One observation per stats interval. Hysteresis avoids reacting to a
// single moderate spike or a static loading screen with few fresh frames.
struct QualityBudget {
    bool reduced = false;
    unsigned high = 0, low = 0;

    // Returns true only when the presentation quality changes.
    bool observe(double busy) {
        if (!std::isfinite(busy) || busy < 0.) {
            high = low = 0;
            return false;
        }
        if (!reduced) {
            high = busy >= .80 ? high + 1 : 0;
            if (busy >= .95 || high >= 2) {
                reduced = true;
                high = low = 0;
                return true;
            }
        } else {
            low = busy <= .40 ? low + 1 : 0;
            if (low >= 4) {
                reduced = false;
                high = low = 0;
                return true;
            }
        }
        return false;
    }
};
