#pragma once
#include <algorithm>
#include <deque>
#include <cmath>

// Position in captured video only, in seconds from a monotonic origin.
// The screen stays at native resolution on pause. While paused, up to
// 120 smaller frames are retained. No history exists during live play.
struct Playback {
    enum Mode { Live = 0, Reading = 1, CatchingUp = 2 };
    Mode mode = Live;
    double cursor = 0, tick = 0;
    int rate = 2;
    void advance(double now) {
        if (mode == CatchingUp) {
            cursor += std::max(0., now - tick) * rate;
            if (cursor >= now - .001) mode = Live;
        }
        if (mode == Live) cursor = now;
        tick = now;
    }
    void command(char key, double now) {
        advance(now);
        if (key == 'l') {
            mode = Live;
            cursor = now;
        } else if (key == 'p') {
            mode = mode == Reading ? CatchingUp : Reading;
        } else if ((key >= '2' && key <= '9') || key == '0') {
            rate = key == '0' ? 10 : key-'0';
        }
    }
};

struct VideoHistory {
    struct Frame {
        double time;
        Surface image;
    };
    std::deque<Frame> frames;
    static constexpr size_t limit = 120;
    static constexpr double horizon = 10.0;
    double displayed = -1;
    void clear() {
        frames.clear();
        displayed = -1;
    }

    // Limit each sampled image to 640x360. At most 106 MiB of BGRA pixels.
    // Keep the previous sample when the source is static.
    void append(Screen& gpu, double now) {
        if (!frames.empty() && now - frames.back().time < .080) return;
        Surface image;
        if (frames.size() == limit || (!frames.empty() && frames.front().time < now - horizon)) {
            image = std::move(frames.front().image);
            frames.pop_front();
        } else {
            double scale=std::min({1.,640./gpu.source.w,360./gpu.source.h});
            gpu.allocate(image,std::max(1u,unsigned(gpu.source.w*scale)),
                               std::max(1u,unsigned(gpu.source.h*scale)));
        }
        gpu.draw(image,gpu.source,gpu.picture);
        frames.push_back({now,std::move(image)});
        while (frames.size()>1 && frames.front().time < now - horizon) frames.pop_front();
    }

    bool show(Screen& gpu, Playback& replay, double now) {
        if (replay.mode != Playback::CatchingUp || frames.empty()) return false;
        replay.cursor=std::max({replay.cursor,now-horizon,frames.front().time});
        while (frames.size()>1 && frames[1].time <= replay.cursor) frames.pop_front();
        if (frames.front().time==displayed) return false;
        displayed=frames.front().time;
        gpu.draw(gpu.output,frames.front().image,gpu.picture,gpu.color);
        if (gpu.swap) winrt::check_hresult(gpu.swap->Present(0,0));
        return true;
    }
};
