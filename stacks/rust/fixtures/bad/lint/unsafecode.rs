// expect: lint unsafe_code
fn main() {
    let n = 5_i32;
    let p = &raw const n;
    // SAFETY: `p` points at `n`, which is alive here.
    let copy = unsafe { *p };
    println!("{copy}");
}
