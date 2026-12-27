// expect: lint clippy::unused_result_ok
fn main() {
    std::fs::remove_file("old.txt").ok();
}
