/* From the DARPA TRACTOR PUBLIC-Test-Corpus (github.com/DARPA-TRACTOR-Program/PUBLIC-Test-Corpus),
   Copyright (c) 2026 Massachusetts Institute of Technology, MIT License. Include of lib.h replaced by stdint.h. */
#include <stdint.h>

uint32_t rev16(uint32_t a) {
    a = ((a & 0xAAAA) >> 1) | ((a & 0x5555) << 1);
    a = ((a & 0xCCCC) >> 2) | ((a & 0x3333) << 2);
    a = ((a & 0xF0F0) >> 4) | ((a & 0x0F0F) << 4);
    a = ((a & 0xFF00) >> 8) | ((a & 0x00FF) << 8);
    return a;
}
