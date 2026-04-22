# Task: Shared Pydantic Schemas + Module Init

## Description
Create shared Pydantic response schemas in `app/schemas/common.py` (ErrorDetail, ErrorResponse, PaginatedResponse) and wire up all `__init__.py` files for new packages (models, schemas, routers, services, repositories, utils). Ensure all ORM models are importable from `app.models` via a consolidated `__init__.py`.

## Background
This task finalizes the project structure by creating the package scaffolding that all subsequent steps depend on. The shared schemas define the standard API error and pagination response shapes used across every endpoint. The `__init__.py` files establish the Python package hierarchy and — critically — the `app/models/__init__.py` re-exports all ORM models so that Alembic's `env.py` can import them with a single line, ensuring `Base.metadata` is fully populated.

## Technical Requirements
1. Create `backend/app/schemas/__init__.py` (empty).
2. Create `backend/app/schemas/common.py` with:
   - `ErrorDetail(BaseModel)`: `field: str | None = None`, `message: str`
   - `ErrorResponse(BaseModel)`: `error: str`, `details: list[ErrorDetail] = []`
   - `PaginatedResponse(BaseModel, Generic[T])`: `items: list[T]`, `total: int`, `page: int`, `page_size: int`, `pages: int`
     - Use `TypeVar("T")` for generic typing.

3. Create empty `__init__.py` files for all new packages:
   - `backend/app/routers/__init__.py`
   - `backend/app/services/__init__.py`
   - `backend/app/repositories/__init__.py`
   - `backend/app/utils/__init__.py`

4. Update `backend/app/models/__init__.py` to import and re-export all models:
   ```python
   from app.models.drug import Drug, DrugAlias, DrugPrice, PriceHistory
   from app.models.user import User, Alert, SavedMedicine, FamilyMember, FamilyMedicine
   from app.models.pharmacy import Pharmacy
   from app.models.subscription import RazorpaySubscription
   from app.models.push import PushSubscription
   from app.models.affiliate import AffiliateClick

   __all__ = [
       "Drug", "DrugAlias", "DrugPrice", "PriceHistory",
       "User", "Alert", "SavedMedicine", "FamilyMember", "FamilyMedicine",
       "Pharmacy", "RazorpaySubscription", "PushSubscription", "AffiliateClick",
   ]
   ```

5. Create `backend/tests/test_schemas_common.py`:
   - Test `ErrorResponse` instantiation and serialization.
   - Test `PaginatedResponse` with a concrete type.
   - Test that all 13 model classes are importable from `app.models`.

## Dependencies
- Tasks 3–5 (All ORM Models) — models must exist to be re-exported.
- Task 2 (Database Engine) — `Base` must exist for models to import.

## Implementation Approach

### Files to create / modify
| Action | Path |
|--------|------|
| Create | `backend/app/schemas/__init__.py` |
| Create | `backend/app/schemas/common.py` |
| Create | `backend/app/routers/__init__.py` |
| Create | `backend/app/services/__init__.py` |
| Create | `backend/app/repositories/__init__.py` |
| Create | `backend/app/utils/__init__.py` |
| Modify | `backend/app/models/__init__.py` |
| Create | `backend/tests/test_schemas_common.py` |

### Code patterns

#### `app/schemas/common.py`
```python
from typing import Generic, TypeVar
from pydantic import BaseModel

T = TypeVar("T")

class ErrorDetail(BaseModel):
    field: str | None = None
    message: str

class ErrorResponse(BaseModel):
    error: str
    details: list[ErrorDetail] = []

class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
    pages: int
```

#### Test — `tests/test_schemas_common.py`
```python
from app.schemas.common import ErrorResponse, ErrorDetail, PaginatedResponse
from pydantic import BaseModel

def test_error_response():
    err = ErrorResponse(error="Not found", details=[ErrorDetail(field="id", message="Invalid")])
    assert err.error == "Not found"
    assert len(err.details) == 1

def test_paginated_response():
    class Item(BaseModel):
        name: str
    resp = PaginatedResponse[Item](items=[Item(name="x")], total=1, page=1, page_size=10, pages=1)
    assert resp.items[0].name == "x"
    assert resp.pages == 1

def test_all_models_importable():
    from app.models import (
        Drug, DrugAlias, DrugPrice, PriceHistory,
        User, Alert, SavedMedicine, FamilyMember, FamilyMedicine,
        Pharmacy, RazorpaySubscription, PushSubscription, AffiliateClick,
    )
    assert len({Drug, DrugAlias, DrugPrice, PriceHistory,
                User, Alert, SavedMedicine, FamilyMember, FamilyMedicine,
                Pharmacy, RazorpaySubscription, PushSubscription, AffiliateClick}) == 13
```

## Acceptance Criteria

### Scenario: Shared schemas are valid Pydantic models
**Given** `app/schemas/common.py` is created
**When** `ErrorResponse` and `PaginatedResponse` are instantiated with valid data
**Then** they serialize to dict/JSON without errors

### Scenario: PaginatedResponse is generic
**Given** `PaginatedResponse` is parameterized with a concrete model `Item`
**When** instantiated with `items=[Item(...)]`
**Then** the items are correctly typed and accessible

### Scenario: All 13 models importable from app.models
**Given** `app/models/__init__.py` re-exports all models
**When** `from app.models import Drug, User, Pharmacy, ...` is executed
**Then** all 13 model classes are successfully imported

### Scenario: Package init files exist
**Given** the new package directories (routers, services, repositories, utils, schemas)
**When** their `__init__.py` files are checked
**Then** each directory contains an `__init__.py` file

### Scenario: Unit tests pass
**Given** `backend/tests/test_schemas_common.py`
**When** `pytest backend/tests/test_schemas_common.py` is run
**Then** all tests pass with exit code 0

## Metadata
- **Complexity**: Low
- **Labels**: backend, schemas, project-structure, step-02
- **Required Skills**: Python, Pydantic, project organization
