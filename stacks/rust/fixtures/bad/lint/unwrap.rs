// expect: lint clippy::unwrap_used
fn main() {
    let first = std::env::args().next().unwrap();
    println!("{first}");
}
