#[no_mangle] pub extern "C" fn my_abs(x: i32) -> i32 { x.wrapping_abs() }
#[no_mangle] pub extern "C" fn wrap_idx(a: i32, n: i32) -> i32 { if n > 0 { a.rem_euclid(n) } else { 0 } }
#[no_mangle] pub extern "C" fn shr(x: i32, s: u8) -> i32 { x >> (s & 31) }
#[no_mangle] pub extern "C" fn popcnt(v: u32) -> i32 { v.count_ones() as i32 }
#[no_mangle] pub extern "C" fn avg(a: i32, b: i32) -> i32 { ((a as i64 + b as i64) / 2) as i32 }
