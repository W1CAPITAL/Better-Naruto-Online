#pragma once
#include <cstdint>
#include <cmath>
#include <algorithm>

// Only a sparse grid of the displayed window is used for registration.
// Discard occluded samples instead of assuming the foreground is empty.
struct ArenaMatch {
    static constexpr int cols=40,rows=24;
    int x=0,y=0;
    float score=0;
    bool active() const {return score>=.165f;}
    static ArenaMatch locate(const std::uint8_t* grid,unsigned pitch,int w,int h,
                             const std::uint8_t* bg,int bw,int bh) {
        ArenaMatch best;
        int cx=(w-bw)/2,cy=(h-bh)/2;
        auto test=[&](int left,int top,int stride) {
            int count=0,total=0;
            for (int j=1;j<rows-1;j+=stride) {
                int sy=((2*j+1)*h)/(2*rows)-top;
                if (sy<0 || sy>=bh) continue;
                for(int i=1;i<cols-1;i+=stride) {
                    int sx=((2*i+1)*w)/(2*cols)-left;
                    if(sx<0 || sx>=bw) continue;
                    auto a=grid+j*pitch+4*i, b=bg+4*(sy*bw+sx);
                    int error=std::max({std::abs(a[0]-b[0]),std::abs(a[1]-b[1]),std::abs(a[2]-b[2])});
                    count+=std::max(0,24-error);
                    ++total;
                }
            }
            float s=total>120/(stride*stride)?count/(24.f*total):0.f;
            if(s>best.score) best={left,top,s};
        };
        test(cx,cy,2);
        for(int j=-120;j<=120;j+=8)
            for(int i=-160;i<=160;i+=8) test(cx+i,cy+j,2);
        if (best.score<.09f) return {};
        cx=best.x;
        cy=best.y;
        best={};
        test(cx,cy,1);
        for(int j=-8;j<=8;++j)
            for(int i=-8;i<=8;++i) test(cx+i,cy+j,1);
        return best;
    }
};
