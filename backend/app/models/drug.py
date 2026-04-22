import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.database import Base


class Drug(Base):
    __tablename__ = "drugs"

    id = sa.Column(UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()"))
    canonical_name = sa.Column(sa.String(255), nullable=False, index=True)
    brand_name = sa.Column(sa.String(255), nullable=True)
    salt_composition = sa.Column(sa.Text, nullable=True)
    dosage_form = sa.Column(sa.String(100), nullable=True)
    strength = sa.Column(sa.String(100), nullable=True)
    manufacturer = sa.Column(sa.String(255), nullable=True)
    is_generic = sa.Column(sa.Boolean, server_default=sa.text("false"))
    dpco_scheduled = sa.Column(sa.Boolean, server_default=sa.text("false"))
    nppa_ceiling_price = sa.Column(sa.Numeric(10, 2), nullable=True)
    rxnorm_cui = sa.Column(sa.String(20), nullable=True, index=True)
    needs_review = sa.Column(sa.Boolean, server_default=sa.text("false"))
    created_at = sa.Column(sa.DateTime(timezone=True), server_default=sa.text("now()"))
    updated_at = sa.Column(sa.DateTime(timezone=True), server_default=sa.text("now()"))

    aliases = relationship("DrugAlias", back_populates="drug")
    prices = relationship("DrugPrice", back_populates="drug")


class DrugAlias(Base):
    __tablename__ = "drug_aliases"
    __table_args__ = (
        sa.UniqueConstraint("drug_id", "alias_name", "source", name="uq_drug_alias_source"),
    )

    id = sa.Column(UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()"))
    drug_id = sa.Column(UUID(as_uuid=True), sa.ForeignKey("drugs.id"), nullable=False, index=True)
    alias_name = sa.Column(sa.String(255), nullable=False)
    source = sa.Column(sa.String(50), nullable=False)
    created_at = sa.Column(sa.DateTime(timezone=True), server_default=sa.text("now()"))

    drug = relationship("Drug", back_populates="aliases")


class DrugPrice(Base):
    __tablename__ = "drug_prices"
    __table_args__ = (
        sa.UniqueConstraint("drug_id", "pharmacy_id", name="uq_drug_pharmacy_price"),
    )

    id = sa.Column(UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()"))
    drug_id = sa.Column(UUID(as_uuid=True), sa.ForeignKey("drugs.id"), nullable=False)
    pharmacy_id = sa.Column(UUID(as_uuid=True), sa.ForeignKey("pharmacies.id"), nullable=False)
    price = sa.Column(sa.Numeric(10, 2), nullable=False)
    mrp = sa.Column(sa.Numeric(10, 2), nullable=True)
    discount_pct = sa.Column(sa.Numeric(5, 2), nullable=True)
    in_stock = sa.Column(sa.Boolean, server_default=sa.text("true"))
    source_url = sa.Column(sa.Text, nullable=True)
    normalization_confidence = sa.Column(sa.Numeric(3, 2), nullable=True)
    scraped_at = sa.Column(sa.DateTime(timezone=True), server_default=sa.text("now()"))

    drug = relationship("Drug", back_populates="prices")


class PriceHistory(Base):
    """TimescaleDB hypertable — no real PK in the database.
    SQLAlchemy requires a PK for ORM mapping, so we use a composite
    surrogate PK (drug_id + pharmacy_id + recorded_at). The actual
    migration creates the table without a PK constraint."""
    __tablename__ = "price_history"
    __table_args__ = (
        sa.Index("ix_price_history_drug_time", "drug_id", sa.desc(sa.column("recorded_at"))),
        {"implicit_returning": False},
    )

    drug_id = sa.Column(UUID(as_uuid=True), sa.ForeignKey("drugs.id"), primary_key=True)
    pharmacy_id = sa.Column(UUID(as_uuid=True), sa.ForeignKey("pharmacies.id"), primary_key=True)
    price = sa.Column(sa.Numeric(10, 2), nullable=False)
    mrp = sa.Column(sa.Numeric(10, 2), nullable=True)
    recorded_at = sa.Column(sa.DateTime(timezone=True), server_default=sa.text("now()"), primary_key=True)
