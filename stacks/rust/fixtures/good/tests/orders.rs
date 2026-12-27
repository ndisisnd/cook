//! Tests of the public API.

#[test]
fn a_total_that_does_not_fit_is_an_error() {
    let order = orders::parse(r#"{"price_cents": 4000000000, "quantity": 2}"#).unwrap();
    assert!(matches!(order.total(), Err(orders::OrderError::TooLarge)));
}
