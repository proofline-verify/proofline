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
    int32_t sum = 0;
    int n = 0;
    if (f == 0) {
        return 0;
    }
    for (int i = 0; i < 4; i++) {
        if (f->valid_mask & (1u << i)) {
            sum += (int32_t)f->raw[i] - f->offset;
            n++;
        }
    }
    if (n == 0) {
        return 0;
    }
    return (int16_t)(sum / n);
}

/* Clamp each sample into [lo, hi] in place; returns how many were changed. */
int clamp_samples(int16_t *s, int count, int16_t lo, int16_t hi)
{
    int changed = 0;
    if (s == 0 || count <= 0) {
        return 0;
    }
    if (count > 4) {
        count = 4;
    }
    for (int i = 0; i < count; i++) {
        if (s[i] < lo) {
            s[i] = lo;
            changed++;
        } else if (s[i] > hi) {
            s[i] = hi;
            changed++;
        }
    }
    return changed;
}
