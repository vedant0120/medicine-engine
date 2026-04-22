import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

from app.models.database import Base


class PushSubscription(Base):
    __tablename__ = "push_subscriptions"

    id = sa.Column(UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()"))
    user_id = sa.Column(UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False, index=True)
    endpoint = sa.Column(sa.Text, unique=True, nullable=False)
    p256dh = sa.Column(sa.Text, nullable=False)
    auth = sa.Column(sa.Text, nullable=False)
    created_at = sa.Column(sa.DateTime(timezone=True), server_default=sa.text("now()"))
