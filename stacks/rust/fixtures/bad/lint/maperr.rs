// expect: lint clippy::map_err_ignore
fn port(text: &str) -> Result<u16, String> {
    text.parse().map_err(|_| "bad port".to_owned())
}

fn main() {
    println!("{:?}", port("80"));
}
