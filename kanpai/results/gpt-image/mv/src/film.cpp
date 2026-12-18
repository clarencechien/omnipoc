// Render a sequence of planar GBR images to FFmpeg's rawvideo input.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>

#if defined(__AVX512VNNI__) && !defined(PORTABLE)
#include <immintrin.h>
#define USE_VNNI
#endif

namespace {
constexpr int w = 1672, h = 941, W = 1920, H = 1080;
constexpr int fps = 25, frames = 4940;
using Pixel = unsigned char;
struct Cue {
    std::string id;
    double start, z, x, y, z2, x2, y2;
};
struct Tap {
    int base;
    signed char weights[4];
};

alignas(64) Pixel image[3][h][w], output[3][H][W], row[w];
alignas(64) int offsets[W];
alignas(64) signed char kernels[W][4];

// Four-tap cubic kernel. Scale by 126 so a unit weight fits a signed byte.
Tap kernel(double p, int size) {
    p = std::clamp(p, 1., size - 2.001);
    int k = int(std::floor(p));
    double f = p - k, g = 1 - f;
    int a = std::round(-.6 * f * g * g * 126);
    int d = std::round(-.6 * f * f * g * 126);
    int c = std::round((.6 * f + 1.8 * f * f - 1.4 * f * f * f) * 126);
    return {k - 1, {static_cast<signed char>(a), static_cast<signed char>(126 - a - c - d),
                    static_cast<signed char>(c), static_cast<signed char>(d)}};
}

Pixel sample(int value) {
    return static_cast<Pixel>(std::clamp((value + 63) / 126, 0, 255));
}

void horizontal(Pixel *dst) {
#ifdef USE_VNNI
    static_assert(W % 16 == 0);
    for (int i = 0; i < W; i += 16) {
        auto q = _mm512_i32gather_epi32(_mm512_load_si512(offsets + i), row, 1);
        auto m = _mm512_dpbusd_epi32(_mm512_set1_epi32(63), q, _mm512_load_si512(kernels + i));
        auto r = _mm512_cvttps_epi32(_mm512_mul_ps(_mm512_cvtepi32_ps(m), _mm512_set1_ps(1.f / 126)));
        _mm_storeu_si128(reinterpret_cast<__m128i *>(dst + i),
                         _mm512_cvtusepi32_epi8(_mm512_max_epi32(_mm512_setzero_si512(), r)));
    }
#else
    for (int i = 0; i < W; ++i) {
        const auto *s = row + offsets[i];
        const auto *k = kernels[i];
        dst[i] = sample(s[0] * k[0] + s[1] * k[1] + s[2] * k[2] + s[3] * k[3]);
    }
#endif
}

void render(double zoom, double x, double y) {
    // Leave a two-pixel margin for cubic interpolation on either side.
    double step = (w - 4.) / W / zoom;
    for (int i = 0; i < W; ++i) {
        auto t = kernel(1.5 + x * (w - 4 - W * step) + (i + .5) * step, w);
        offsets[i] = t.base;
        std::memcpy(kernels[i], t.weights, 4);
    }
    for (int j = 0; j < H; ++j) {
        auto t = kernel(1.5 + y * (h - 4 - H * step) + (j + .5) * step, h);
        const auto *k = t.weights;
        for (int ch = 0; ch < 3; ++ch) {
            const auto *s = image[ch] + t.base;
            for (int i = 0; i < w; ++i) {
                row[i] = sample(s[0][i] * k[0] + s[1][i] * k[1] + s[2][i] * k[2] + s[3][i] * k[3]);
            }
            horizontal(output[ch][j]);
        }
    }
}
} // namespace

int main() {
    std::ifstream file("camera.txt");
    std::vector<Cue> cues;
    Cue cue;
    while (file >> cue.id >> cue.start >> cue.z >> cue.x >> cue.y >> cue.z2 >> cue.x2 >> cue.y2)
        cues.push_back(cue);
    if (!file.eof() || cues.empty() || cues.front().start != 0) return 1;

    for (size_t k = 0; k < cues.size(); ++k) {
        const auto &p = cues[k];
        int start = std::round(p.start * fps);
        int end = k + 1 == cues.size() ? frames : std::round(cues[k + 1].start * fps);
        std::cerr << p.id << "  [" << start << ", " << end << ")\n";
        std::ifstream raw(p.id + ".gbr", std::ios::binary);
        if (end <= start || !raw.read(reinterpret_cast<char *>(image), sizeof(image))) return 2;
        for (int i = start; i < end; ++i) {
            double t = double(i - start) / std::max(1, end - start - 1);
            t = .55 * t + .45 * (3 - 2 * t) * t * t;
            render(p.z + (p.z2 - p.z) * t, p.x + (p.x2 - p.x) * t, p.y + (p.y2 - p.y) * t);
            if (std::fwrite(output, 1, sizeof(output), stdout) != sizeof(output)) return 3;
        }
    }
    return std::fflush(stdout) ? 4 : 0;
}
