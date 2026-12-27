//! Orders read from JSON, with every value checked while it is parsed.

use serde::{Deserialize, Serialize};

/// Why an order could not be read.
#[derive(Debug, thiserror::Error)]
#[non_exhaustive]
pub enum OrderError {
    /// The text is not a valid order.
    #[error("the order is not valid JSON")]
    Parse(#[from] serde_json::Error),
    /// The total does not fit.
    #[error("the total is too large")]
    TooLarge,
}

/// A quantity from 1 to 100.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(try_from = "u32", into = "u32")]
pub struct Quantity(u32);

impl TryFrom<u32> for Quantity {
    type Error = &'static str;

    fn try_from(value: u32) -> Result<Self, Self::Error> {
        if (1..=100).contains(&value) {
            Ok(Self(value))
        } else {
            Err("quantity must be from 1 to 100")
        }
    }
}

impl From<Quantity> for u32 {
    fn from(value: Quantity) -> Self {
        value.0
    }
}

/// One order.
#[derive(Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Order {
    /// Price of one item, in cents.
    pub price_cents: u32,
    /// How many items.
    pub quantity: Quantity,
}

impl Order {
    /// The total in cents.
    ///
    /// # Errors
    ///
    /// Returns [`OrderError::TooLarge`] when the total does not fit.
    pub fn total(&self) -> Result<u32, OrderError> {
        self.price_cents
            .checked_mul(self.quantity.0)
            .ok_or(OrderError::TooLarge)
    }
}

/// Reads one order.
///
/// # Errors
///
/// Returns [`OrderError::Parse`] when the text is not a valid order.
#[tracing::instrument(skip_all)]
pub fn parse(text: &str) -> Result<Order, OrderError> {
    Ok(serde_json::from_str(text)?)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn total_is_price_times_quantity() {
        let order = parse(r#"{"price_cents": 250, "quantity": 4}"#).unwrap();
        assert_eq!(order.total().unwrap(), 1000);
    }

    #[test]
    fn a_bad_quantity_is_refused() {
        assert!(parse(r#"{"price_cents": 250, "quantity": 0}"#).is_err());
    }
}
