# Payment events

We send a POST request with a JSON body to your address for every event.

```json
{ "type": "payment.succeeded", "orderId": 12 }
```

| Type | Meaning |
|---|---|
| `payment.succeeded` | The customer has paid the order |
| `payment.failed` | The customer tried to pay and it did not work |

More types may be added later. Answer every event that you received with a 2xx status, also the types that you do not use. We send an event again when we get another answer.

## Headers

- `content-type`: always `application/json`
- `x-payments-signature`: HMAC-SHA256 of the exact bytes of the request body, made with your webhook secret, in lower-case hex
