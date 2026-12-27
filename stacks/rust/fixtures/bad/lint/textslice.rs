// expect: lint clippy::string_slice
fn main() {
    let name = String::from("héllo");
    println!("{}", &name[..2]);
}
