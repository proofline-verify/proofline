// One-shot idiomatic translation (agent-written, untested).
#[no_mangle]
pub extern "C" fn rev16(a: u32) -> u32 {
    (a as u16).reverse_bits() as u32
}
