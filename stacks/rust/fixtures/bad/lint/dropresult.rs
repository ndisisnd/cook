// expect: lint clippy::let_underscore_must_use
fn main() {
    let _ = std::fs::remove_file("old.txt");
}
