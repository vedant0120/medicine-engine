"""Initial schema with TimescaleDB hypertable.

Revision ID: 001
Revises:
Create Date: 2026-04-16
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

revision = "001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    # Enable TimescaleDB
    op.execute("CREATE EXTENSION IF NOT EXISTS timescaledb CASCADE")

    # 1. drugs (no FKs)
    op.create_table(
        "drugs",
        sa.Column("id", UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("canonical_name", sa.String(255), nullable=False),
        sa.Column("brand_name", sa.String(255)),
        sa.Column("salt_composition", sa.Text),
        sa.Column("dosage_form", sa.String(100)),
        sa.Column("strength", sa.String(100)),
        sa.Column("manufacturer", sa.String(255)),
        sa.Column("is_generic", sa.Boolean, server_default=sa.text("false")),
        sa.Column("dpco_scheduled", sa.Boolean, server_default=sa.text("false")),
        sa.Column("nppa_ceiling_price", sa.Numeric(10, 2)),
        sa.Column("rxnorm_cui", sa.String(20)),
        sa.Column("needs_review", sa.Boolean, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("idx_drugs_canonical_name", "drugs", ["canonical_name"])
    op.create_index("idx_drugs_rxnorm_cui", "drugs", ["rxnorm_cui"])
    op.create_index("idx_drugs_salt_composition", "drugs", ["salt_composition"])

    # 2. pharmacies (no FKs)
    op.create_table(
        "pharmacies",
        sa.Column("id", UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False, unique=True),
        sa.Column("type", sa.String(20), nullable=False),
        sa.Column("website_url", sa.String(500)),
        sa.Column("affiliate_url_tmpl", sa.Text),
        sa.Column("commission_type", sa.String(20)),
        sa.Column("commission_value", sa.Numeric(8, 2)),
        sa.Column("logo_url", sa.String(500)),
        sa.Column("is_active", sa.Boolean, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.CheckConstraint("type IN ('online', 'offline', 'government')", name="ck_pharmacy_type"),
    )

    # 3. users (no FKs)
    op.create_table(
        "users",
        sa.Column("id", UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("name", sa.String(255)),
        sa.Column("auth_provider", sa.String(10), nullable=False),
        sa.Column("password_hash", sa.String(255)),
        sa.Column("subscription_tier", sa.String(10), server_default="free"),
        sa.Column("subscription_expiry", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.CheckConstraint("auth_provider IN ('email', 'google')", name="ck_user_auth_provider"),
        sa.CheckConstraint("subscription_tier IN ('free', 'plus', 'family')", name="ck_user_subscription_tier"),
    )

    # 4. drug_aliases (FK → drugs)
    op.create_table(
        "drug_aliases",
        sa.Column("id", UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("drug_id", UUID(as_uuid=True), sa.ForeignKey("drugs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("alias_name", sa.String(255), nullable=False),
        sa.Column("source", sa.String(50), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.UniqueConstraint("drug_id", "alias_name", "source", name="uq_drug_alias_source"),
    )
    op.create_index("idx_drug_aliases_drug_id", "drug_aliases", ["drug_id"])

    # 5. drug_prices (FK → drugs, pharmacies)
    op.create_table(
        "drug_prices",
        sa.Column("id", UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("drug_id", UUID(as_uuid=True), sa.ForeignKey("drugs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("pharmacy_id", UUID(as_uuid=True), sa.ForeignKey("pharmacies.id", ondelete="CASCADE"), nullable=False),
        sa.Column("price", sa.Numeric(10, 2), nullable=False),
        sa.Column("mrp", sa.Numeric(10, 2)),
        sa.Column("discount_pct", sa.Numeric(5, 2)),
        sa.Column("in_stock", sa.Boolean, server_default=sa.text("true")),
        sa.Column("source_url", sa.Text),
        sa.Column("normalization_confidence", sa.Numeric(3, 2)),
        sa.Column("scraped_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.UniqueConstraint("drug_id", "pharmacy_id", name="uq_drug_pharmacy_price"),
    )
    op.create_index("idx_drug_prices_drug_id", "drug_prices", ["drug_id"])

    # 6. price_history (FK → drugs, pharmacies) — becomes hypertable
    op.create_table(
        "price_history",
        sa.Column("drug_id", UUID(as_uuid=True), sa.ForeignKey("drugs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("pharmacy_id", UUID(as_uuid=True), sa.ForeignKey("pharmacies.id", ondelete="CASCADE"), nullable=False),
        sa.Column("price", sa.Numeric(10, 2), nullable=False),
        sa.Column("mrp", sa.Numeric(10, 2)),
        sa.Column("recorded_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.execute("SELECT create_hypertable('price_history', 'recorded_at', chunk_time_interval => INTERVAL '7 days')")
    op.execute("SELECT add_retention_policy('price_history', INTERVAL '90 days')")
    op.create_index("idx_price_history_drug_time", "price_history", ["drug_id", sa.text("recorded_at DESC")])

    # 7. alerts (FK → users, drugs)
    op.create_table(
        "alerts",
        sa.Column("id", UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("drug_id", UUID(as_uuid=True), sa.ForeignKey("drugs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("target_price", sa.Numeric(10, 2), nullable=False),
        sa.Column("channel", sa.String(10), server_default="email"),
        sa.Column("is_active", sa.Boolean, server_default=sa.text("true")),
        sa.Column("last_triggered_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.CheckConstraint("channel IN ('email', 'push', 'both')", name="ck_alert_channel"),
    )
    op.create_index("idx_alerts_user_id", "alerts", ["user_id"])
    op.create_index("idx_alerts_drug_id", "alerts", ["drug_id"])

    # 8. saved_medicines (FK → users, drugs)
    op.create_table(
        "saved_medicines",
        sa.Column("id", UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("drug_id", UUID(as_uuid=True), sa.ForeignKey("drugs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("label", sa.String(100)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.UniqueConstraint("user_id", "drug_id", name="uq_user_saved_drug"),
    )

    # 9. family_members (FK → users)
    op.create_table(
        "family_members",
        sa.Column("id", UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("relationship", sa.String(50)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("idx_family_members_user_id", "family_members", ["user_id"])

    # 10. family_medicines (FK → family_members, drugs)
    op.create_table(
        "family_medicines",
        sa.Column("id", UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("family_member_id", UUID(as_uuid=True), sa.ForeignKey("family_members.id", ondelete="CASCADE"), nullable=False),
        sa.Column("drug_id", UUID(as_uuid=True), sa.ForeignKey("drugs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("label", sa.String(100)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.UniqueConstraint("family_member_id", "drug_id", name="uq_family_member_drug"),
    )

    # 11. razorpay_subscriptions (FK → users)
    op.create_table(
        "razorpay_subscriptions",
        sa.Column("id", UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("razorpay_subscription_id", sa.String(100), unique=True, nullable=False),
        sa.Column("razorpay_plan_id", sa.String(100), nullable=False),
        sa.Column("tier", sa.String(10), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("current_start", sa.DateTime(timezone=True)),
        sa.Column("current_end", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("idx_razorpay_subs_user_id", "razorpay_subscriptions", ["user_id"])

    # 12. push_subscriptions (FK → users)
    op.create_table(
        "push_subscriptions",
        sa.Column("id", UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("endpoint", sa.Text, unique=True, nullable=False),
        sa.Column("p256dh", sa.Text, nullable=False),
        sa.Column("auth", sa.Text, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("idx_push_subs_user_id", "push_subscriptions", ["user_id"])

    # 13. affiliate_clicks (FK → users, drugs, pharmacies)
    op.create_table(
        "affiliate_clicks",
        sa.Column("id", UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("drug_id", UUID(as_uuid=True), sa.ForeignKey("drugs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("pharmacy_id", UUID(as_uuid=True), sa.ForeignKey("pharmacies.id", ondelete="CASCADE"), nullable=False),
        sa.Column("clicked_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )
    op.create_index("idx_affiliate_clicks_drug_id", "affiliate_clicks", ["drug_id"])
    op.create_index("idx_affiliate_clicks_pharmacy_id", "affiliate_clicks", ["pharmacy_id"])

    # Continuous aggregate
    op.execute("""
        CREATE MATERIALIZED VIEW price_history_daily
        WITH (timescaledb.continuous) AS
        SELECT
            drug_id,
            pharmacy_id,
            time_bucket('1 day', recorded_at) AS day,
            AVG(price) AS avg_price,
            MIN(price) AS min_price,
            MAX(price) AS max_price
        FROM price_history
        GROUP BY drug_id, pharmacy_id, time_bucket('1 day', recorded_at)
        WITH NO DATA
    """)
    op.execute("""
        SELECT add_continuous_aggregate_policy('price_history_daily',
            start_offset => INTERVAL '3 days',
            end_offset => INTERVAL '1 hour',
            schedule_interval => INTERVAL '1 hour')
    """)


def downgrade():
    op.execute("DROP MATERIALIZED VIEW IF EXISTS price_history_daily CASCADE")
    op.execute("SELECT remove_retention_policy('price_history', if_exists => true)")
    op.drop_table("affiliate_clicks")
    op.drop_table("push_subscriptions")
    op.drop_table("razorpay_subscriptions")
    op.drop_table("family_medicines")
    op.drop_table("family_members")
    op.drop_table("saved_medicines")
    op.drop_table("alerts")
    op.drop_table("price_history")
    op.drop_table("drug_prices")
    op.drop_table("drug_aliases")
    op.drop_table("users")
    op.drop_table("pharmacies")
    op.drop_table("drugs")
    op.execute("DROP EXTENSION IF EXISTS timescaledb CASCADE")
