// expect: lint E0308
fn main() {
    let count: u32 = "three";
    println!("{count}");
}
