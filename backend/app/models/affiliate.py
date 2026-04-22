import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

from app.models.database import Base


class AffiliateClick(Base):
    __tablename__ = "affiliate_clicks"

    id = sa.Column(UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()"))
    user_id = sa.Column(UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True)
    drug_id = sa.Column(UUID(as_uuid=True), sa.ForeignKey("drugs.id"), nullable=False)
    pharmacy_id = sa.Column(UUID(as_uuid=True), sa.ForeignKey("pharmacies.id"), nullable=False)
    clicked_at = sa.Column(sa.DateTime(timezone=True), server_default=sa.text("now()"))
