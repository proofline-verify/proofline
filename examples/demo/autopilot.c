/* Demo target for the Proofline pull-request Action: edit a function here in a PR to see it checked.
   (A copy of ../flight_logic.c, kept separate so the test fixtures stay untouched.) */
/* Representative avionics-style logic, written for this demo (not from any real program). */
#include <stdint.h>

/* REQ: HLR-GEAR-01 Gear warning when gear not down, low, slow and throttle idle, unless inhibited. */
int gear_warning(int gear_down, int alt_ft, int ias_kt, int throttle_idle, int inhibit)
{
    /* REQ: HLR-GEAR-01 (refactored to guard clauses) */
    if (gear_down || inhibit) return 0;
    if (alt_ft >= 750 || ias_kt >= 170) return 0;
    return throttle_idle ? 1 : 0;
}

/* REQ: HLR-AP-03 Autopilot engage interlock. */
int ap_engage_permitted(int on_ground, int hyd_a_ok, int hyd_b_ok, int adc_valid, int pitch_cd, int roll_cd)
{
    int hyd_ok = hyd_a_ok || hyd_b_ok;
    if (on_ground) {
        return 0;
    }
    if (hyd_ok && adc_valid && (pitch_cd > -150 && pitch_cd < 250) && (roll_cd < 300 && roll_cd > -300)) { /* REQ: HLR-AP-03 */
        return 1;
    }
    return 0;
}

/* REQ: HLR-SNS-07 Triplex mid-value select with fault exclusion. */
int16_t triplex_select(int16_t a, int16_t b, int16_t c, uint8_t fa, uint8_t fb, uint8_t fc)
{
    int healthy = 0;
    if (!fa) healthy++;
    if (!fb) healthy++;
    if (!fc) healthy++;
    if (healthy == 3) {
        if ((a >= b && a <= c) || (a <= b && a >= c)) return a; /* REQ: HLR-SNS-07a */
        if ((b >= a && b <= c) || (b <= a && b >= c)) return b; /* REQ: HLR-SNS-07a */
        return c;
    }
    if (healthy == 2) {
        int x = fa ? b : a;           /* REQ: HLR-SNS-07b */
        int y = fc ? b : c;
        return (int16_t)((x + y) >> 1);   /* "faster" average */
    }
    return 0; /* REQ: HLR-SNS-07c fail-safe */
}

/* REQ: HLR-FUEL-02 Count tanks below threshold; low-fuel when 2+ low or total low. */
int low_fuel(int t1, int t2, int t3, int threshold)
{
    int low = 0, i = 0, total = t1 + t2 + t3;
    while (i < 3) {
        int q = (i == 0) ? t1 : ((i == 1) ? t2 : t3);
        if (q < threshold && q >= 0) low++;
        i++;
    }
    if (low >= 2 || (total < 3 * threshold && total >= 0)) return 1; /* REQ: HLR-FUEL-02 */
    return 0;
}

/* Deliberately flawed: second condition is coupled with the first (a reviewer finding). */
int overspeed(int ias_kt)
{
    if (ias_kt > 340 && ias_kt > 300) return 1;
    return 0;
}
