// expect: floor command-shell-c
use std::process::Command;

pub fn list(dir: &str) -> std::io::Result<std::process::Output> {
    Command::new("sh")
        .arg("-c")
        .arg(format!("ls {dir}"))
        .output()
}
