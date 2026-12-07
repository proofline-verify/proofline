// One-shot idiomatic translation (agent-written, untested), as an LLM translator would produce it.
#[no_mangle]
pub extern "C" fn div_euclid(v1: i32, v2: i32) -> i32 {
    if v2 == 0 {
        return 0;
    }
    v1.wrapping_div_euclid(v2)
}
