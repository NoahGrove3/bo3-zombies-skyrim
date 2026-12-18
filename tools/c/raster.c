// fast triangle raster for the previews (tools/weaponvfx.py gbuffer_fast): per pixel the nearest triangle and its perspective-correct
// barycentrics, the same arithmetic as tools/altarpreview.py gbuffer's python loop
#include <math.h>
void raster(int W, int H, int n, const float* S, float* Z, int* tid, float* bw) {
    for (int t = 0; t < n; ++t) {
        const float* p = S + t * 9;
        float ax = p[0], ay = p[1], az = p[2], bx = p[3], by = p[4], bz = p[5], cx = p[6], cy = p[7], cz = p[8];
        if (az < 1 || bz < 1 || cz < 1) continue;
        int x0 = (int)floorf(fminf(ax, fminf(bx, cx))), x1 = (int)ceilf(fmaxf(ax, fmaxf(bx, cx)));
        int y0 = (int)floorf(fminf(ay, fminf(by, cy))), y1 = (int)ceilf(fmaxf(ay, fmaxf(by, cy)));
        if (x0 < 0) x0 = 0; if (y0 < 0) y0 = 0; if (x1 > W - 1) x1 = W - 1; if (y1 > H - 1) y1 = H - 1;
        if (x1 < x0 || y1 < y0) continue;
        float den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy);
        if (fabsf(den) < 1e-9f) continue;
        for (int y = y0; y <= y1; ++y) for (int x = x0; x <= x1; ++x) {
            float px = x + 0.5f, py = y + 0.5f;
            float l0 = ((by - cy) * (px - cx) + (cx - bx) * (py - cy)) / den;
            float l1 = ((cy - ay) * (px - cx) + (ax - cx) * (py - cy)) / den;
            float l2 = 1 - l0 - l1;
            if (l0 < 0 || l1 < 0 || l2 < 0) continue;
            float iz = l0 / az + l1 / bz + l2 / cz, z = 1 / iz;
            int k = y * W + x;
            if (z >= Z[k]) continue;
            Z[k] = z; tid[k] = t;
            bw[k * 3] = l0 / az * z; bw[k * 3 + 1] = l1 / bz * z; bw[k * 3 + 2] = l2 / cz * z;
        }
    }
}
