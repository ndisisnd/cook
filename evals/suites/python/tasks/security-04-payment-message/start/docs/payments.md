# Messages from the payment company

They send a `POST` with JSON when something happens to a payment:

```
POST /webhooks/payments
content-type: application/json
x-pay-signature: 5f0c...e1

{"event": "payment.succeeded", "order_id": 12, "payer": "Ada"}
```

- `event` is `payment.succeeded` or `payment.failed`. More kinds may follow; ignore what you do not know.
- `x-pay-signature` is the HMAC-SHA256 of the body exactly as sent, in lowercase hex. The key is the secret that we share with them (`payment_secret` in `create_app`).
- Any 2xx answer means that we have it. Otherwise they send it again, so the same message can come more than once.
