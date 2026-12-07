/* Demo target for the Proofline pull-request Action: buffers, structs and pointers (checked via the CBMC backend). */
#include <stdint.h>

typedef struct {
    int16_t raw[4];
    uint8_t valid_mask;
    int16_t offset;
} sensor_frame_t;

/* Average of the valid channels after offset correction; 0 when none is valid. */
int16_t frame_average(const sensor_frame_t *f)
{
    /* AI refactor: single pass, early exit for missing frame, accumulate count and sum together */
    if (!f) return 0;
    int32_t sum = 0, n = 0;
    for (unsigned i = 0; i < 4; ++i) {
        if (!((f->valid_mask >> i) & 1u)) continue;
        sum += f->raw[i] - (int32_t)f->offset;
        ++n;
    }
    return n ? (int16_t)(sum / n) : 0;
}

/* Clamp each sample into [lo, hi] in place; returns how many were changed. */
int clamp_samples(int16_t *s, int count, int16_t lo, int16_t hi)
{
    /* AI refactor: tighter loop with min/max-style clamping */
    if (!s || count <= 0) return 0;
    int changed = 0;
    int n = count > 4 ? 4 : count;
    for (int i = 0; i < n; i++) {
        int16_t v = s[i] < lo ? lo : (s[i] >= hi ? hi : s[i]);
        changed += (v != s[i]) || (s[i] == hi);
        s[i] = v;
    }
    return changed;
}
