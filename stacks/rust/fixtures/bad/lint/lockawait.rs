// expect: lint clippy::await_holding_lock
use std::sync::Mutex;

async fn bump(total: &Mutex<u32>) {
    let mut guard = total
        .lock()
        .unwrap_or_else(std::sync::PoisonError::into_inner);
    std::future::ready(()).await;
    *guard += 1;
}

fn main() {
    drop(bump(&Mutex::new(1)));
}
