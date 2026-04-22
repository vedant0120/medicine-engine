import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

from app.models.database import Base


class RazorpaySubscription(Base):
    __tablename__ = "razorpay_subscriptions"

    id = sa.Column(UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()"))
    user_id = sa.Column(UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False, index=True)
    razorpay_subscription_id = sa.Column(sa.String(100), unique=True, nullable=False)
    razorpay_plan_id = sa.Column(sa.String(100), nullable=False)
    tier = sa.Column(sa.String(10), nullable=False)
    status = sa.Column(sa.String(20), nullable=False)
    current_start = sa.Column(sa.DateTime(timezone=True), nullable=True)
    current_end = sa.Column(sa.DateTime(timezone=True), nullable=True)
    created_at = sa.Column(sa.DateTime(timezone=True), server_default=sa.text("now()"))
    updated_at = sa.Column(sa.DateTime(timezone=True), server_default=sa.text("now()"))
