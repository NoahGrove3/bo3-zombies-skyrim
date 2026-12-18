/* (Dec 18) A 2D smoke and fire solver for the particle sprite sheets (Blender's Mantaflow fails in the bpy build that runs here):
   stable fluids - semi-Lagrangian advection, vorticity confinement, buoyancy from temperature, a Jacobi pressure solve - with a
   jittered, flickering source at the floor. Writes chosen frames as raw float32: density, temperature (N*N each).
   fluid2d <N> <frames> <every> <seed> <mode 0 fire|1 smoke|2 mist> <outprefix>
   build: gcc -O3 -march=native -ffast-math -o fluid2d fluid2d.c -lm */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int N;
#define IX(i, j) ((i) + (N + 2) * (j))

static unsigned long long rs = 88172645463325252ULL;
static float frand(void) { rs ^= rs << 13; rs ^= rs >> 7; rs ^= rs << 17; return (rs >> 11) * (1.0f / 9007199254740992.0f); }

static void bnd(int b, float* x) {
	for (int i = 1; i <= N; i++) {
		x[IX(0, i)] = b == 1 ? -x[IX(1, i)] : x[IX(1, i)];
		x[IX(N + 1, i)] = b == 1 ? -x[IX(N, i)] : x[IX(N, i)];
		x[IX(i, 0)] = b == 2 ? -x[IX(i, 1)] : x[IX(i, 1)];
		x[IX(i, N + 1)] = b == 2 ? 0 : x[IX(i, N)];   /* open top */
	}
}

static float samp(const float* f, float x, float y) {
	if (x < 0.5f) x = 0.5f; if (x > N + 0.5f) x = N + 0.5f;
	if (y < 0.5f) y = 0.5f; if (y > N + 0.5f) y = N + 0.5f;
	int i0 = (int)x, j0 = (int)y; float s = x - i0, t = y - j0;
	return (1 - s) * ((1 - t) * f[IX(i0, j0)] + t * f[IX(i0, j0 + 1)]) + s * ((1 - t) * f[IX(i0 + 1, j0)] + t * f[IX(i0 + 1, j0 + 1)]);
}

static void advect(int b, float* d, const float* d0, const float* u, const float* v, float dt) {
	float dt0 = dt * N;
	for (int j = 1; j <= N; j++)
		for (int i = 1; i <= N; i++) {
			float x = i - dt0 * u[IX(i, j)], y = j - dt0 * v[IX(i, j)];
			d[IX(i, j)] = samp(d0, x, y);
		}
	bnd(b, d);
}

static void project(float* u, float* v, float* p, float* div) {
	float h = 1.0f / N;
	for (int j = 1; j <= N; j++)
		for (int i = 1; i <= N; i++) {
			div[IX(i, j)] = -0.5f * h * (u[IX(i + 1, j)] - u[IX(i - 1, j)] + v[IX(i, j + 1)] - v[IX(i, j - 1)]);
			p[IX(i, j)] = 0;
		}
	bnd(0, div); bnd(0, p);
	for (int k = 0; k < 60; k++) {
		for (int j = 1; j <= N; j++)
			for (int i = 1; i <= N; i++)
				p[IX(i, j)] = (div[IX(i, j)] + p[IX(i - 1, j)] + p[IX(i + 1, j)] + p[IX(i, j - 1)] + p[IX(i, j + 1)]) * 0.25f;
		bnd(0, p);
	}
	for (int j = 1; j <= N; j++)
		for (int i = 1; i <= N; i++) {
			u[IX(i, j)] -= 0.5f * (p[IX(i + 1, j)] - p[IX(i - 1, j)]) / h;
			v[IX(i, j)] -= 0.5f * (p[IX(i, j + 1)] - p[IX(i, j - 1)]) / h;
		}
	bnd(1, u); bnd(2, v);
}

int main(int argc, char** argv) {
	if (argc < 7) { fprintf(stderr, "usage: fluid2d N frames every seed mode outprefix\n"); return 1; }
	N = atoi(argv[1]); int frames = atoi(argv[2]), every = atoi(argv[3]); rs ^= (unsigned long long)atoll(argv[4]) * 2654435761ULL;
	int mode = atoi(argv[5]); const char* pre = argv[6]; int warm = argc > 7 ? atoi(argv[7]) : frames / 2;
	size_t S = (size_t)(N + 2) * (N + 2);
	float *u = calloc(S, 4), *v = calloc(S, 4), *u0 = calloc(S, 4), *v0 = calloc(S, 4), *d = calloc(S, 4), *d0 = calloc(S, 4),
		  *T = calloc(S, 4), *T0 = calloc(S, 4), *p = calloc(S, 4), *dv = calloc(S, 4), *w = calloc(S, 4);
	float dt = 0.012f;
	float buoy = mode == 0 ? 4.5f : (mode == 1 ? 1.4f : 0.7f), conf = mode == 0 ? 9.0f : (mode == 1 ? 7.0f : 11.0f);
	float ddis = mode == 0 ? 0.985f : (mode == 1 ? 0.996f : 0.993f), tdis = mode == 0 ? 0.93f : 0.985f;
	float srcR = N * (mode == 0 ? 0.13f : (mode == 1 ? 0.085f : 0.05f));
	float cx = N * 0.5f, cy = N * 0.08f, wob = 0, wobv = 0;
	int outn = 0;
	for (int f = 0; f < frames; f++) {
		/* the source: a disc at the floor, flickering in strength and wandering a little side to side */
		wobv += (frand() - 0.5f) * 0.6f; wobv *= 0.92f; wob += wobv; if (fabsf(wob) > N * 0.06f) wobv -= wob * 0.02f;
		float flick = 0.75f + 0.5f * frand();
		for (int j = 1; j <= N; j++)
			for (int i = 1; i <= N; i++) {
				float dx = i - (cx + wob), dy = (j - cy) * 1.4f, r2 = (dx * dx + dy * dy) / (srcR * srcR);
				if (r2 < 1.0f) {
					float k = (1 - r2) * flick * (0.6f + 0.4f * frand());
					d[IX(i, j)] += k * (mode == 2 ? 0.25f : 0.6f);
					T[IX(i, j)] += k * (mode == 0 ? 1.4f : 0.5f);
					v[IX(i, j)] += k * (mode == 2 ? 0.08f : 0.25f);
					u[IX(i, j)] += (frand() - 0.5f) * k * (mode == 2 ? 1.2f : (mode == 0 ? 0.9f : 0.8f));
				}
			}
		/* forces: buoyancy and vorticity confinement */
		for (int j = 1; j <= N; j++)
			for (int i = 1; i <= N; i++) {
				v[IX(i, j)] += dt * (buoy * T[IX(i, j)] - 0.15f * d[IX(i, j)]);
				w[IX(i, j)] = 0.5f * N * ((v[IX(i + 1, j)] - v[IX(i - 1, j)]) - (u[IX(i, j + 1)] - u[IX(i, j - 1)]));
			}
		for (int j = 2; j < N; j++)
			for (int i = 2; i < N; i++) {
				float gx = fabsf(w[IX(i + 1, j)]) - fabsf(w[IX(i - 1, j)]), gy = fabsf(w[IX(i, j + 1)]) - fabsf(w[IX(i, j - 1)]);
				float l = sqrtf(gx * gx + gy * gy) + 1e-6f; gx /= l; gy /= l;
				u[IX(i, j)] += dt * conf / N * gy * w[IX(i, j)];
				v[IX(i, j)] -= dt * conf / N * gx * w[IX(i, j)];
			}
		project(u, v, p, dv);
		memcpy(u0, u, S * 4); memcpy(v0, v, S * 4);
		advect(1, u, u0, u0, v0, dt); advect(2, v, v0, u0, v0, dt);
		project(u, v, p, dv);
		memcpy(d0, d, S * 4); memcpy(T0, T, S * 4);
		advect(0, d, d0, u, v, dt); advect(0, T, T0, u, v, dt);
		for (size_t k = 0; k < S; k++) { d[k] *= ddis; T[k] *= tdis; }
		if (f >= warm && f % every == 0) {
			char fn[512]; snprintf(fn, sizeof fn, "%s_%03d.raw", pre, outn++);
			FILE* o = fopen(fn, "wb");
			for (int j = 1; j <= N; j++) fwrite(&d[IX(1, j)], 4, N, o);
			for (int j = 1; j <= N; j++) fwrite(&T[IX(1, j)], 4, N, o);
			fclose(o);
		}
	}
	printf("%d frames written\n", outn);
	return 0;
}
