// expect: lint clippy::cast_possible_truncation
fn main() {
    let n = std::env::args().count();
    println!("{}", n as u8);
}
