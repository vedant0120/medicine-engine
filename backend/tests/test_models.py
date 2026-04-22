from app.models.drug import Drug, DrugAlias, DrugPrice, PriceHistory
from app.models.user import User, Alert, SavedMedicine, FamilyMember, FamilyMedicine
from app.models.pharmacy import Pharmacy
from app.models.subscription import RazorpaySubscription
from app.models.push import PushSubscription
from app.models.affiliate import AffiliateClick
from app.schemas.common import ErrorResponse, ErrorDetail, PaginatedResponse
from pydantic import BaseModel


# --- Drug models ---

def test_drug_tablename():
    assert Drug.__tablename__ == "drugs"


def test_drug_columns():
    cols = {c.name for c in Drug.__table__.columns}
    assert "canonical_name" in cols
    assert "dpco_scheduled" in cols
    assert "nppa_ceiling_price" in cols
    assert "rxnorm_cui" in cols


def test_drug_alias_unique_constraint():
    constraint_names = {c.name for c in DrugAlias.__table__.constraints if hasattr(c, "name") and c.name}
    assert "uq_drug_alias_source" in constraint_names


def test_drug_price_unique_constraint():
    constraint_names = {c.name for c in DrugPrice.__table__.constraints if hasattr(c, "name") and c.name}
    assert "uq_drug_pharmacy_price" in constraint_names


def test_price_history_composite_pk():
    pk_cols = [c.name for c in PriceHistory.__table__.columns if c.primary_key]
    assert set(pk_cols) == {"drug_id", "pharmacy_id", "recorded_at"}


# --- User models ---

def test_user_table_names():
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


# --- Pharmacy + misc models ---

def test_misc_table_names():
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


# --- All 13 models importable ---

def test_all_models_importable():
    from app.models import (
        Drug, DrugAlias, DrugPrice, PriceHistory,
        User, Alert, SavedMedicine, FamilyMember, FamilyMedicine,
        Pharmacy, RazorpaySubscription, PushSubscription, AffiliateClick,
    )
    assert len({Drug, DrugAlias, DrugPrice, PriceHistory,
                User, Alert, SavedMedicine, FamilyMember, FamilyMedicine,
                Pharmacy, RazorpaySubscription, PushSubscription, AffiliateClick}) == 13


# --- Schemas ---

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
