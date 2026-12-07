#include <stdint.h>
int32_t my_abs(int32_t x) { return x < 0 ? -x : x; }
int32_t wrap_idx(int32_t a, int32_t n) { return n > 0 ? a % n : 0; }
int32_t shr(int32_t x, uint8_t s) { return (int32_t)((uint32_t)x >> (s & 31)); }
int32_t popcnt(uint32_t v) { int32_t c = 0; while (v) { c += v & 1; v >>= 1; } return c; }
int32_t avg(int32_t a, int32_t b) { return (int32_t)(((int64_t)a + b) / 2); }
