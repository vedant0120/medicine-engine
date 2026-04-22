# Task: User + Alert + Family ORM Models

## Description
Create `app/models/user.py` with five SQLAlchemy ORM models — `User`, `Alert`, `SavedMedicine`, `FamilyMember`, and `FamilyMedicine` — covering user accounts, price alerts, saved medicines, and family medicine tracking. All models use UUID primary keys with `gen_random_uuid()` and TIMESTAMPTZ timestamps.

## Background
The user domain supports the application's personalization features: accounts (email or Google OAuth), price drop alerts, saved medicine lists, and family medicine management (a Plus/Family tier feature). CHECK constraints enforce valid enum-like values at the database level for `auth_provider`, `subscription_tier`, and alert `channel`. The family model allows users to track medicines for dependents (children, parents, etc.).

## Technical Requirements
1. Create `backend/app/models/user.py` with the following models:

2. **`User`** model (`users` table):
   - `id`: UUID PK, `server_default=text("gen_random_uuid()")`
   - `email`: `String(255)`, unique=True, nullable=False, indexed
   - `name`: `String(255)`, nullable=True
   - `auth_provider`: `String(10)`, nullable=False, `CheckConstraint("auth_provider IN ('email', 'google')", name="ck_user_auth_provider")`
   - `password_hash`: `String(255)`, nullable=True (null for Google OAuth users)
   - `subscription_tier`: `String(10)`, server_default="free", `CheckConstraint("subscription_tier IN ('free', 'plus', 'family')", name="ck_user_subscription_tier")`
   - `subscription_expiry`: `DateTime(timezone=True)`, nullable=True
   - `created_at`: `DateTime(timezone=True)`, server_default=text("now()")
   - `updated_at`: `DateTime(timezone=True)`, server_default=text("now()")
   - Relationships: `alerts`, `saved_medicines`, `family_members`

3. **`Alert`** model (`alerts` table):
   - `id`: UUID PK with `gen_random_uuid()`
   - `user_id`: UUID FK → `users.id`, nullable=False, indexed
   - `drug_id`: UUID FK → `drugs.id`, nullable=False, indexed
   - `target_price`: `Numeric(10, 2)`, nullable=False
   - `channel`: `String(10)`, server_default="email", `CheckConstraint("channel IN ('email', 'push', 'both')", name="ck_alert_channel")`
   - `is_active`: `Boolean`, server_default=text("true")
   - `last_triggered_at`: `DateTime(timezone=True)`, nullable=True
   - `created_at`: `DateTime(timezone=True)`, server_default=text("now()")

4. **`SavedMedicine`** model (`saved_medicines` table):
   - `id`: UUID PK with `gen_random_uuid()`
   - `user_id`: UUID FK → `users.id`, nullable=False
   - `drug_id`: UUID FK → `drugs.id`, nullable=False
   - `label`: `String(100)`, nullable=True (user-defined label like "Dad's BP medicine")
   - `created_at`: `DateTime(timezone=True)`, server_default=text("now()")
   - `UniqueConstraint("user_id", "drug_id", name="uq_user_saved_drug")`

5. **`FamilyMember`** model (`family_members` table):
   - `id`: UUID PK with `gen_random_uuid()`
   - `user_id`: UUID FK → `users.id`, nullable=False, indexed
   - `name`: `String(255)`, nullable=False
   - `relationship`: `String(50)`, nullable=True (e.g., "mother", "son")
   - `created_at`: `DateTime(timezone=True)`, server_default=text("now()")
   - Relationship: `medicines` → FamilyMedicine

6. **`FamilyMedicine`** model (`family_medicines` table):
   - `id`: UUID PK with `gen_random_uuid()`
   - `family_member_id`: UUID FK → `family_members.id`, nullable=False
   - `drug_id`: UUID FK → `drugs.id`, nullable=False
   - `label`: `String(100)`, nullable=True
   - `created_at`: `DateTime(timezone=True)`, server_default=text("now()")
   - `UniqueConstraint("family_member_id", "drug_id", name="uq_family_member_drug")`

7. Create `backend/tests/test_models_user.py`:
   - Test table names for all 5 models.
   - Test that `User` has CHECK constraints for `auth_provider` and `subscription_tier`.
   - Test that `SavedMedicine` has the unique constraint `uq_user_saved_drug`.

## Dependencies
- Task 2 (Database Engine + Session Factory) — `Base` from `app.models.database`.
- Task 3 (Drug ORM Models) — FK references to `drugs.id`.

## Implementation Approach

### Files to create
| Action | Path |
|--------|------|
| Create | `backend/app/models/user.py` |
| Create | `backend/tests/test_models_user.py` |

### Code patterns
- Same UUID/timestamp patterns as Task 3.
- CHECK constraints via `sa.CheckConstraint(...)` in `__table_args__`.
- Relationships use `relationship("TargetModel", back_populates=...)` or `relationship("TargetModel")` for one-directional.
- Foreign keys reference table names: `ForeignKey("users.id")`, `ForeignKey("drugs.id")`.

### Example test — `tests/test_models_user.py`
```python
from app.models.user import User, Alert, SavedMedicine, FamilyMember, FamilyMedicine

def test_table_names():
    assert User.__tablename__ == "users"
    assert Alert.__tablename__ == "alerts"
    assert SavedMedicine.__tablename__ == "saved_medicines"
    assert FamilyMember.__tablename__ == "family_members"
    assert FamilyMedicine.__tablename__ == "family_medicines"

def test_user_check_constraints():
    constraint_names = {c.name for c in User.__table__.constraints if hasattr(c, "name") and c.name}
    assert "ck_user_auth_provider" in constraint_names
    assert "ck_user_subscription_tier" in constraint_names

def test_saved_medicine_unique_constraint():
    constraint_names = {c.name for c in SavedMedicine.__table__.constraints if hasattr(c, "name") and c.name}
    assert "uq_user_saved_drug" in constraint_names
```

## Acceptance Criteria

### Scenario: All user-domain tables defined
**Given** the models in `app/models/user.py`
**When** the table names are inspected
**Then** tables `users`, `alerts`, `saved_medicines`, `family_members`, `family_medicines` are defined

### Scenario: User CHECK constraints enforced
**Given** the `User` model
**When** its constraints are inspected
**Then** `ck_user_auth_provider` restricts to ('email', 'google') and `ck_user_subscription_tier` restricts to ('free', 'plus', 'family')

### Scenario: Alert channel CHECK constraint
**Given** the `Alert` model
**When** its constraints are inspected
**Then** `ck_alert_channel` restricts to ('email', 'push', 'both')

### Scenario: SavedMedicine unique constraint
**Given** the `SavedMedicine` model
**When** its constraints are inspected
**Then** `uq_user_saved_drug` enforces uniqueness on (user_id, drug_id)

### Scenario: FamilyMedicine unique constraint
**Given** the `FamilyMedicine` model
**When** its constraints are inspected
**Then** `uq_family_member_drug` enforces uniqueness on (family_member_id, drug_id)

### Scenario: Unit tests pass
**Given** `backend/tests/test_models_user.py`
**When** `pytest backend/tests/test_models_user.py` is run
**Then** all tests pass with exit code 0

## Metadata
- **Complexity**: Medium
- **Labels**: backend, models, orm, user, alerts, family, step-02
- **Required Skills**: Python, SQLAlchemy ORM, PostgreSQL CHECK constraints
