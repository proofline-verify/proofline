/* Rewrites of functions in ../flight_logic.c, in the style of AI refactors/translations (written for this
   benchmark). Naming: <orig>__ok_* must be equivalent; <orig>__bug_* contain one subtle behavioural change. */
#include <stdint.h>

/* De Morgan rewrite, guard-clause style: equivalent. */
int gear_warning__ok_guards(int gear_down, int alt_ft, int ias_kt, int throttle_idle, int inhibit)
{
    if (gear_down || inhibit) return 0;
    if (alt_ft >= 750 || ias_kt >= 170) return 0;
    return throttle_idle ? 1 : 0;
}

/* Boundary slip: < 750 became <= 750. */
int gear_warning__bug_boundary(int gear_down, int alt_ft, int ias_kt, int throttle_idle, int inhibit)
{
    if (!gear_down && alt_ft <= 750 && ias_kt < 170 && throttle_idle && !inhibit) return 1;
    return 0;
}

/* Truthiness slip: throttle_idle == 1 instead of non-zero (differs only for values other than 0/1). */
int gear_warning__bug_truthy(int gear_down, int alt_ft, int ias_kt, int throttle_idle, int inhibit)
{
    if (!gear_down && alt_ft < 750 && ias_kt < 170 && throttle_idle == 1 && !inhibit) return 1;
    return 0;
}

/* Restructured interlock with a ternary: equivalent. */
int ap_engage_permitted__ok_flat(int on_ground, int hyd_a_ok, int hyd_b_ok, int adc_valid, int pitch_cd, int roll_cd)
{
    int attitude_ok = pitch_cd > -150 && pitch_cd < 250 && roll_cd > -300 && roll_cd < 300;
    return (!on_ground && (hyd_a_ok || hyd_b_ok) && adc_valid && attitude_ok) ? 1 : 0;
}

/* Dropped redundancy: requires BOTH hydraulic systems. */
int ap_engage_permitted__bug_and(int on_ground, int hyd_a_ok, int hyd_b_ok, int adc_valid, int pitch_cd, int roll_cd)
{
    if (on_ground) return 0;
    if (hyd_a_ok && hyd_b_ok && adc_valid && (pitch_cd > -150 && pitch_cd < 250) && (roll_cd < 300 && roll_cd > -300)) return 1;
    return 0;
}

/* Rewritten mid-value select using min/max formulation: equivalent. */
int16_t triplex_select__ok_minmax(int16_t a, int16_t b, int16_t c, uint8_t fa, uint8_t fb, uint8_t fc)
{
    int healthy = (fa == 0) + (fb == 0) + (fc == 0);
    if (healthy == 3) {
        int hi = a > b ? a : b;
        int lo = a > b ? b : a;
        int m = c < hi ? c : hi;
        return (int16_t)(m > lo ? m : lo);
    }
    if (healthy == 2) {
        int x = fa ? b : a;
        int y = fc ? b : c;
        return (int16_t)((x + y) / 2);
    }
    return 0;
}

/* Averaging via shift: (x+y)>>1 rounds toward -inf, original /2 rounds toward 0 (negative odd sums differ). */
int16_t triplex_select__bug_shift(int16_t a, int16_t b, int16_t c, uint8_t fa, uint8_t fb, uint8_t fc)
{
    int healthy = 0;
    if (!fa) healthy++;
    if (!fb) healthy++;
    if (!fc) healthy++;
    if (healthy == 3) {
        if ((a >= b && a <= c) || (a <= b && a >= c)) return a;
        if ((b >= a && b <= c) || (b <= a && b >= c)) return b;
        return c;
    }
    if (healthy == 2) {
        int x = fa ? b : a;
        int y = fc ? b : c;
        return (int16_t)((x + y) >> 1);
    }
    return 0;
}

/* Loop rewritten as straight-line code: equivalent. */
int low_fuel__ok_unrolled(int t1, int t2, int t3, int threshold)
{
    int low = (t1 < threshold && t1 >= 0) + (t2 < threshold && t2 >= 0) + (t3 < threshold && t3 >= 0);
    int total = t1 + t2 + t3;
    return (low >= 2 || (total < 3 * threshold && total >= 0)) ? 1 : 0;
}

/* Off-by-one loop bound: only checks two tanks. */
int low_fuel__bug_offbyone(int t1, int t2, int t3, int threshold)
{
    int low = 0, i = 0, total = t1 + t2 + t3;
    while (i < 2) {
        int q = (i == 0) ? t1 : ((i == 1) ? t2 : t3);
        if (q < threshold && q >= 0) low++;
        i++;
    }
    if (low >= 2 || (total < 3 * threshold && total >= 0)) return 1;
    return 0;
}

/* Overflow-sensitive rewrite: total compared via t1 + t2 + t3 < 3*threshold rearranged as t1 < 3*threshold - t2 - t3
   (differs only where 32-bit arithmetic wraps). */
int low_fuel__bug_overflow(int t1, int t2, int t3, int threshold)
{
    int low = 0, i = 0, total = t1 + t2 + t3;
    while (i < 3) {
        int q = (i == 0) ? t1 : ((i == 1) ? t2 : t3);
        if (q < threshold && q >= 0) low++;
        i++;
    }
    if (low >= 2 || (t1 < 3 * threshold - t2 - t3 && total >= 0)) return 1;
    return 0;
}
