import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

from app.models.database import Base


class ScraperRun(Base):
    __tablename__ = "scraper_runs"

    id = sa.Column(UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()"))
    source = sa.Column(sa.String(50), nullable=False)
    status = sa.Column(sa.String(20), nullable=False)
    items_scraped = sa.Column(sa.Integer, default=0)
    items_ingested = sa.Column(sa.Integer, default=0)
    items_failed = sa.Column(sa.Integer, default=0)
    error_message = sa.Column(sa.Text, nullable=True)
    started_at = sa.Column(sa.DateTime(timezone=True), server_default=sa.text("now()"))
    completed_at = sa.Column(sa.DateTime(timezone=True), nullable=True)
