# Task: Pharmacy + Subscription + Push + Affiliate ORM Models

## Description
Create four model files — `app/models/pharmacy.py`, `app/models/subscription.py`, `app/models/push.py`, and `app/models/affiliate.py` — covering pharmacies, Razorpay subscription tracking, web push subscriptions, and affiliate click analytics. These complete the remaining 4 of the 13 database tables.

## Background
Pharmacies are the price sources (1mg, PharmEasy, Tata 1mg, Jan Aushadhi, etc.) and can be online, offline, or government-run. Razorpay subscriptions track Plus/Family tier billing. Push subscriptions store Web Push API credentials for browser notifications. Affiliate clicks track outbound referral traffic for monetization analytics. Together with Tasks 3–4, these models complete the full 13-table schema.

## Technical Requirements
1. **`Pharmacy`** model in `backend/app/models/pharmacy.py` (`pharmacies` table):
   - `id`: UUID PK, `server_default=text("gen_random_uuid()")`
   - `name`: `String(255)`, nullable=False, unique=True
   - `type`: `String(20)`, nullable=False, `CheckConstraint("type IN ('online', 'offline', 'government')", name="ck_pharmacy_type")`
   - `website_url`: `String(500)`, nullable=True
   - `affiliate_url_tmpl`: `Text`, nullable=True (template with `{drug_slug}` placeholder)
   - `commission_type`: `String(20)`, nullable=True (e.g., "cpa", "cps")
   - `commission_value`: `Numeric(8, 2)`, nullable=True
   - `logo_url`: `String(500)`, nullable=True
   - `is_active`: `Boolean`, server_default=text("true")
   - `created_at`: `DateTime(timezone=True)`, server_default=text("now()")
   - `updated_at`: `DateTime(timezone=True)`, server_default=text("now()")

2. **`RazorpaySubscription`** model in `backend/app/models/subscription.py` (`razorpay_subscriptions` table):
   - `id`: UUID PK with `gen_random_uuid()`
   - `user_id`: UUID FK → `users.id`, nullable=False, indexed
   - `razorpay_subscription_id`: `String(100)`, unique=True, nullable=False
   - `razorpay_plan_id`: `String(100)`, nullable=False
   - `tier`: `String(10)`, nullable=False (plus/family)
   - `status`: `String(20)`, nullable=False (created, authenticated, active, paused, cancelled, expired)
   - `current_start`: `DateTime(timezone=True)`, nullable=True
   - `current_end`: `DateTime(timezone=True)`, nullable=True
   - `created_at`: `DateTime(timezone=True)`, server_default=text("now()")
   - `updated_at`: `DateTime(timezone=True)`, server_default=text("now()")

3. **`PushSubscription`** model in `backend/app/models/push.py` (`push_subscriptions` table):
   - `id`: UUID PK with `gen_random_uuid()`
   - `user_id`: UUID FK → `users.id`, nullable=False, indexed
   - `endpoint`: `Text`, unique=True, nullable=False
   - `p256dh`: `Text`, nullable=False
   - `auth`: `Text`, nullable=False
   - `created_at`: `DateTime(timezone=True)`, server_default=text("now()")

4. **`AffiliateClick`** model in `backend/app/models/affiliate.py` (`affiliate_clicks` table):
   - `id`: UUID PK with `gen_random_uuid()`
   - `user_id`: UUID FK → `users.id`, nullable=True (anonymous clicks allowed)
   - `drug_id`: UUID FK → `drugs.id`, nullable=False
   - `pharmacy_id`: UUID FK → `pharmacies.id`, nullable=False
   - `clicked_at`: `DateTime(timezone=True)`, server_default=text("now()")
   - Index on `(pharmacy_id, clicked_at)` for analytics queries

5. Create `backend/tests/test_models_misc.py`:
   - Test table names for all 4 models.
   - Test `Pharmacy` CHECK constraint `ck_pharmacy_type`.
   - Test `RazorpaySubscription` has unique constraint on `razorpay_subscription_id`.
   - Test `AffiliateClick.user_id` is nullable.

## Dependencies
- Task 2 (Database Engine + Session Factory) — `Base` from `app.models.database`.
- Task 3 (Drug ORM Models) — FK references to `drugs.id` from `AffiliateClick`.
- Task 4 (User ORM Models) — FK references to `users.id` from multiple models.

## Implementation Approach

### Files to create
| Action | Path |
|--------|------|
| Create | `backend/app/models/pharmacy.py` |
| Create | `backend/app/models/subscription.py` |
| Create | `backend/app/models/push.py` |
| Create | `backend/app/models/affiliate.py` |
| Create | `backend/tests/test_models_misc.py` |

### Code patterns
- Same UUID/timestamp/Base patterns as Tasks 3–4.
- Each file defines a single model for clean separation.
- CHECK constraints in `__table_args__`.
- `AffiliateClick.user_id` explicitly sets `nullable=True`.

### Example test — `tests/test_models_misc.py`
```python
from app.models.pharmacy import Pharmacy
from app.models.subscription import RazorpaySubscription
from app.models.push import PushSubscription
from app.models.affiliate import AffiliateClick

def test_table_names():
    assert Pharmacy.__tablename__ == "pharmacies"
    assert RazorpaySubscription.__tablename__ == "razorpay_subscriptions"
    assert PushSubscription.__tablename__ == "push_subscriptions"
    assert AffiliateClick.__tablename__ == "affiliate_clicks"

def test_pharmacy_check_constraint():
    names = {c.name for c in Pharmacy.__table__.constraints if hasattr(c, "name") and c.name}
    assert "ck_pharmacy_type" in names

def test_affiliate_click_user_nullable():
    col = AffiliateClick.__table__.c.user_id
    assert col.nullable is True
```

## Acceptance Criteria

### Scenario: All 4 remaining tables defined
**Given** the models across the four new files
**When** table names are inspected
**Then** `pharmacies`, `razorpay_subscriptions`, `push_subscriptions`, `affiliate_clicks` are defined

### Scenario: Pharmacy type CHECK constraint
**Given** the `Pharmacy` model
**When** its constraints are inspected
**Then** `ck_pharmacy_type` restricts to ('online', 'offline', 'government')

### Scenario: RazorpaySubscription unique on external ID
**Given** the `RazorpaySubscription` model
**When** its columns are inspected
**Then** `razorpay_subscription_id` has `unique=True`

### Scenario: PushSubscription unique endpoint
**Given** the `PushSubscription` model
**When** its columns are inspected
**Then** `endpoint` has `unique=True`

### Scenario: AffiliateClick allows anonymous
**Given** the `AffiliateClick` model
**When** `user_id` column is inspected
**Then** `nullable` is `True`

### Scenario: Unit tests pass
**Given** `backend/tests/test_models_misc.py`
**When** `pytest backend/tests/test_models_misc.py` is run
**Then** all tests pass with exit code 0

## Metadata
- **Complexity**: Medium
- **Labels**: backend, models, orm, pharmacy, subscription, push, affiliate, step-02
- **Required Skills**: Python, SQLAlchemy ORM, PostgreSQL
