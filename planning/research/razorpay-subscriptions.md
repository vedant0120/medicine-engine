# Razorpay Subscriptions API

## Auth
Basic Auth: `key_id:key_secret` on all requests to `https://api.razorpay.com`

## Create a Plan
**Endpoint:** `POST /v1/plans`

Required fields:
- `period`: `daily` | `weekly` | `monthly` | `quarterly` | `yearly`
- `interval`: integer (e.g., 1 = every 1 month)
- `item.name`, `item.amount` (paise), `item.currency` (INR)

```python
import razorpay
client = razorpay.Client(auth=("KEY_ID", "KEY_SECRET"))
client.plan.create({
    "period": "monthly",
    "interval": 1,
    "item": {"name": "Plus Plan", "amount": 9900, "currency": "INR"}
})
```

## Create a Subscription
**Endpoint:** `POST /v1/subscriptions`

Required: `plan_id`, `total_count`
Optional: `start_at` (unix timestamp — use for free trial), `customer_notify`, `quantity`

```python
client.subscription.create({
    "plan_id": "plan_XXXXX",
    "total_count": 12,
    "customer_notify": True,
    "start_at": 1735689600  # future timestamp = free trial until then
})
```

## Free Trial
Set `start_at` to a future timestamp. Period between auth payment and `start_at` is the trial. No separate trial field.

## Webhook Events
| Event | Trigger |
|---|---|
| `subscription.authenticated` | Customer completes auth payment |
| `subscription.activated` | First charge succeeds |
| `subscription.charged` | Each successful recurring charge |
| `subscription.pending` | Charge failed, retrying |
| `subscription.halted` | All retries exhausted |
| `subscription.cancelled` | Subscription cancelled |
| `subscription.completed` | All billing cycles done |
| `subscription.paused` | Paused |
| `subscription.resumed` | Resumed |

## Webhook Signature Verification (Python)
```python
# Using SDK (recommended)
client.utility.verify_webhook_signature(raw_body, signature, webhook_secret)

# Manual
import hmac, hashlib
expected = hmac.new(webhook_secret.encode(), raw_body.encode(), hashlib.sha256).hexdigest()
assert hmac.compare_digest(expected, received_signature)
```
**Critical:** Use raw request body — do not parse before verification.

## Pause / Resume / Cancel
```python
client.subscription.pause(sub_id, {"pause_at": "now"})
client.subscription.resume(sub_id, {"resume_at": "now"})
client.subscription.cancel(sub_id, {"cancel_at_cycle_end": False})  # True = end of cycle
```

## Python SDK
```bash
pip install razorpay
```
- GitHub: https://github.com/razorpay/razorpay-python
- Docs: https://razorpay.com/docs/api/payments/subscriptions/
