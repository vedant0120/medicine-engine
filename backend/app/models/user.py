import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.database import Base


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        sa.CheckConstraint("auth_provider IN ('email', 'google')", name="ck_user_auth_provider"),
        sa.CheckConstraint("subscription_tier IN ('free', 'plus', 'family')", name="ck_user_subscription_tier"),
    )

    id = sa.Column(UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()"))
    email = sa.Column(sa.String(255), unique=True, nullable=False, index=True)
    name = sa.Column(sa.String(255), nullable=True)
    auth_provider = sa.Column(sa.String(10), nullable=False)
    password_hash = sa.Column(sa.String(255), nullable=True)
    subscription_tier = sa.Column(sa.String(10), server_default="free")
    subscription_expiry = sa.Column(sa.DateTime(timezone=True), nullable=True)
    created_at = sa.Column(sa.DateTime(timezone=True), server_default=sa.text("now()"))
    updated_at = sa.Column(sa.DateTime(timezone=True), server_default=sa.text("now()"))

    alerts = relationship("Alert", back_populates="user")
    saved_medicines = relationship("SavedMedicine", back_populates="user")
    family_members = relationship("FamilyMember", back_populates="user")


class Alert(Base):
    __tablename__ = "alerts"
    __table_args__ = (
        sa.CheckConstraint("channel IN ('email', 'push', 'both')", name="ck_alert_channel"),
    )

    id = sa.Column(UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()"))
    user_id = sa.Column(UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False, index=True)
    drug_id = sa.Column(UUID(as_uuid=True), sa.ForeignKey("drugs.id"), nullable=False, index=True)
    target_price = sa.Column(sa.Numeric(10, 2), nullable=False)
    channel = sa.Column(sa.String(10), server_default="email")
    is_active = sa.Column(sa.Boolean, server_default=sa.text("true"))
    last_triggered_at = sa.Column(sa.DateTime(timezone=True), nullable=True)
    created_at = sa.Column(sa.DateTime(timezone=True), server_default=sa.text("now()"))

    user = relationship("User", back_populates="alerts")


class SavedMedicine(Base):
    __tablename__ = "saved_medicines"
    __table_args__ = (
        sa.UniqueConstraint("user_id", "drug_id", name="uq_user_saved_drug"),
    )

    id = sa.Column(UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()"))
    user_id = sa.Column(UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False)
    drug_id = sa.Column(UUID(as_uuid=True), sa.ForeignKey("drugs.id"), nullable=False)
    label = sa.Column(sa.String(100), nullable=True)
    created_at = sa.Column(sa.DateTime(timezone=True), server_default=sa.text("now()"))

    user = relationship("User", back_populates="saved_medicines")


class FamilyMember(Base):
    __tablename__ = "family_members"

    id = sa.Column(UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()"))
    user_id = sa.Column(UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False, index=True)
    name = sa.Column(sa.String(255), nullable=False)
    relationship_ = sa.Column("relationship", sa.String(50), nullable=True)
    created_at = sa.Column(sa.DateTime(timezone=True), server_default=sa.text("now()"))

    user = relationship("User", back_populates="family_members")
    medicines = relationship("FamilyMedicine", back_populates="family_member")


class FamilyMedicine(Base):
    __tablename__ = "family_medicines"
    __table_args__ = (
        sa.UniqueConstraint("family_member_id", "drug_id", name="uq_family_member_drug"),
    )

    id = sa.Column(UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()"))
    family_member_id = sa.Column(UUID(as_uuid=True), sa.ForeignKey("family_members.id"), nullable=False)
    drug_id = sa.Column(UUID(as_uuid=True), sa.ForeignKey("drugs.id"), nullable=False)
    label = sa.Column(sa.String(100), nullable=True)
    created_at = sa.Column(sa.DateTime(timezone=True), server_default=sa.text("now()"))

    family_member = relationship("FamilyMember", back_populates="medicines")
