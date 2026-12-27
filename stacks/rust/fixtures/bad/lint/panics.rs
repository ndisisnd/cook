// expect: lint clippy::panic
fn main() {
    if std::env::args().count() > 9 {
        panic!("too many");
    }
}
