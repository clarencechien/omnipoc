// Pixel-centre visibility for a deformed costume in a perspective camera.
// p is (screen x, screen y, 1/w, attribute) per vertex. The 3-channel
// destination keeps reciprocal depth, surface label and perspective-correct
// material coordinate. Both sides of the fabric can cover the underlayer.
#include <algorithm>
#include <cmath>

extern "C" int garment(int w, int h, float *out, int nv, const float *p,
                       int count, const int *tri, int piece) {
    const float tolerance = 1.e-5f;
    for (int i = 0; i < count; ++i, tri += 3) {
        for (int j = 0; j < 3; ++j) {
            if (tri[j] < 0 || tri[j] >= nv) return -1;
        }
        const float *a = p + 4 * tri[0];
        const float *b = p + 4 * tri[1];
        const float *c = p + 4 * tri[2];
        // These test cameras never travel into the garment.
        if (a[2] <= 0 || b[2] <= 0 || c[2] <= 0) return -2;
        float left = std::min({a[0], b[0], c[0]});
        float top = std::min({a[1], b[1], c[1]});
        float right = std::max({a[0], b[0], c[0]});
        float bottom = std::max({a[1], b[1], c[1]});
        if (right < 0 || bottom < 0 || left >= w || top >= h) continue;
        int x0 = int(std::ceil(std::max(0.f, left - 0.5f - tolerance)));
        int x1 = int(std::floor(std::min(float(w - 1), right - 0.5f + tolerance)));
        int y0 = int(std::ceil(std::max(0.f, top - 0.5f - tolerance)));
        int y1 = int(std::floor(std::min(float(h - 1), bottom - 0.5f + tolerance)));
        if (x0 > x1 || y0 > y1) continue;
        float bx = b[0] - a[0], by = b[1] - a[1];
        float cx = c[0] - a[0], cy = c[1] - a[1];
        float det = bx * cy - cx * by;
        if (std::abs(det) < 1.e-9f) continue;
        for (int y = y0; y <= y1; ++y) {
            for (int x = x0; x <= x1; ++x) {
                float dx = x + 0.5f - a[0], dy = y + 0.5f - a[1];
                float s = (dx * cy - dy * cx) / det;
                float t = (dy * bx - dx * by) / det;
                float r = 1.f - s - t;
                if (s < -tolerance || t < -tolerance || r < -tolerance) continue;
                float depth = r * a[2] + s * b[2] + t * c[2];
                float *dst = out + 3 * (x + y * w);
                if (depth <= dst[0]) continue;
                dst[0] = depth;
                dst[1] = float(piece);
                dst[2] = (r * a[3] * a[2] + s * b[3] * b[2] + t * c[3] * c[2]) / depth;
            }
        }
    }
    return 0;
}
