import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

from app.models.database import Base


class Pharmacy(Base):
    __tablename__ = "pharmacies"
    __table_args__ = (
        sa.CheckConstraint("type IN ('online', 'offline', 'government')", name="ck_pharmacy_type"),
    )

    id = sa.Column(UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()"))
    name = sa.Column(sa.String(255), nullable=False, unique=True)
    type = sa.Column(sa.String(20), nullable=False)
    website_url = sa.Column(sa.String(500), nullable=True)
    affiliate_url_tmpl = sa.Column(sa.Text, nullable=True)
    commission_type = sa.Column(sa.String(20), nullable=True)
    commission_value = sa.Column(sa.Numeric(8, 2), nullable=True)
    logo_url = sa.Column(sa.String(500), nullable=True)
    is_active = sa.Column(sa.Boolean, server_default=sa.text("true"))
    created_at = sa.Column(sa.DateTime(timezone=True), server_default=sa.text("now()"))
    updated_at = sa.Column(sa.DateTime(timezone=True), server_default=sa.text("now()"))
