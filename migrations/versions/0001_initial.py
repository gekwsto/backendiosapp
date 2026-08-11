"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-08-11
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("dev_identifier", sa.String(255), unique=True, nullable=True),
        sa.Column("apple_user_id", sa.String(255), unique=True, nullable=True),
        sa.Column("email", sa.String(320), nullable=True),
        sa.Column("locale", sa.String(2), nullable=False, server_default="el"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "birth_profiles",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("user_id", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False),
        sa.Column("birth_date", sa.Date, nullable=False),
        sa.Column("birth_time", sa.Time, nullable=True),
        sa.Column("birth_time_known", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("birth_city", sa.String(255), nullable=False),
        sa.Column("birth_country", sa.String(255), nullable=True),
        sa.Column("latitude", sa.Float, nullable=True),
        sa.Column("longitude", sa.Float, nullable=True),
        sa.Column("timezone", sa.String(64), nullable=True),
        sa.Column("zodiac_sign", sa.String(20), nullable=False),
        sa.Column("moon_sign", sa.String(20), nullable=True),
        sa.Column("ascendant_sign", sa.String(20), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "natal_charts",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("user_id", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False),
        sa.Column("house_system", sa.String(20), nullable=False, server_default="placidus"),
        sa.Column("ascendant_sign", sa.String(20), nullable=True),
        sa.Column("ascendant_degree", sa.Float, nullable=True),
        sa.Column("midheaven_sign", sa.String(20), nullable=True),
        sa.Column("midheaven_degree", sa.Float, nullable=True),
        sa.Column("personalization_confidence", sa.String(10), nullable=False, server_default="partial"),
        sa.Column("provider", sa.String(30), nullable=False),
        sa.Column("is_mock_data", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("calculated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "natal_planets",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("natal_chart_id", sa.Uuid(as_uuid=True), sa.ForeignKey("natal_charts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("body", sa.String(10), nullable=False),
        sa.Column("sign", sa.String(20), nullable=False),
        sa.Column("degree_in_sign", sa.Float, nullable=False),
        sa.Column("longitude", sa.Float, nullable=False),
        sa.Column("house", sa.Integer, nullable=True),
        sa.Column("is_retrograde", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.UniqueConstraint("natal_chart_id", "body", name="uq_natal_planet_chart_body"),
    )

    op.create_table(
        "natal_aspects",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("natal_chart_id", sa.Uuid(as_uuid=True), sa.ForeignKey("natal_charts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("body_a", sa.String(10), nullable=False),
        sa.Column("body_b", sa.String(10), nullable=False),
        sa.Column("aspect_type", sa.String(15), nullable=False),
        sa.Column("exact_angle", sa.Float, nullable=False),
        sa.Column("orb", sa.Float, nullable=False),
    )

    op.create_table(
        "daily_astrology_data",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("date", sa.Date, nullable=False),
        sa.Column("planetary_positions", sa.JSON, nullable=False),
        sa.Column("provider", sa.String(30), nullable=False),
        sa.Column("calculated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("date", name="uq_daily_astrology_date"),
    )

    op.create_table(
        "daily_generic_horoscopes",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("date", sa.Date, nullable=False),
        sa.Column("sign", sa.String(20), nullable=False),
        sa.Column("period", sa.String(10), nullable=False, server_default="daily"),
        sa.Column("language", sa.String(2), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("summary", sa.Text, nullable=False),
        sa.Column("prediction", sa.Text, nullable=False),
        sa.Column("source_provider", sa.String(30), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("date", "sign", "period", "language", name="uq_generic_horoscope_slot"),
    )

    op.create_table(
        "partners",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("user_id", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("nickname", sa.String(100), nullable=True),
        sa.Column("birth_date", sa.Date, nullable=False),
        sa.Column("birth_time", sa.Time, nullable=True),
        sa.Column("birth_time_known", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("birth_city", sa.String(255), nullable=False),
        sa.Column("birth_country", sa.String(255), nullable=True),
        sa.Column("latitude", sa.Float, nullable=True),
        sa.Column("longitude", sa.Float, nullable=True),
        sa.Column("timezone", sa.String(64), nullable=True),
        sa.Column("zodiac_sign", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_partners_user_id", "partners", ["user_id"])

    op.create_table(
        "daily_personal_forecasts",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("user_id", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("date", sa.Date, nullable=False),
        sa.Column("language", sa.String(2), nullable=False),
        sa.Column("summary", sa.Text, nullable=False),
        sa.Column("advice", sa.Text, nullable=False),
        sa.Column("lucky_number", sa.Integer, nullable=False),
        sa.Column("lucky_color", sa.String(50), nullable=False),
        sa.Column("key_transits", sa.JSON, nullable=False),
        sa.Column("personalization_confidence", sa.String(10), nullable=False),
        sa.Column("ai_provider", sa.String(30), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "date", "language", name="uq_personal_forecast_slot"),
    )

    op.create_table(
        "forecast_scores",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("forecast_id", sa.Uuid(as_uuid=True), sa.ForeignKey("daily_personal_forecasts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("category", sa.String(10), nullable=False),
        sa.Column("score", sa.Integer, nullable=False),
        sa.Column("text", sa.Text, nullable=False),
        sa.UniqueConstraint("forecast_id", "category", name="uq_forecast_score_category"),
    )

    op.create_table(
        "compatibility_reports",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("user_id", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("partner_id", sa.Uuid(as_uuid=True), sa.ForeignKey("partners.id", ondelete="CASCADE"), nullable=False),
        sa.Column("language", sa.String(2), nullable=False),
        sa.Column("overall_score", sa.Integer, nullable=False),
        sa.Column("love_score", sa.Integer, nullable=False),
        sa.Column("emotional_score", sa.Integer, nullable=False),
        sa.Column("communication_score", sa.Integer, nullable=False),
        sa.Column("sexual_chemistry_score", sa.Integer, nullable=False),
        sa.Column("long_term_score", sa.Integer, nullable=False),
        sa.Column("strengths", sa.JSON, nullable=False),
        sa.Column("challenges", sa.JSON, nullable=False),
        sa.Column("advice", sa.Text, nullable=False),
        sa.Column("confidence", sa.String(10), nullable=False),
        sa.Column("ai_provider", sa.String(30), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "partner_id", "language", name="uq_compatibility_slot"),
    )

    op.create_table(
        "synastry_aspects",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("report_id", sa.Uuid(as_uuid=True), sa.ForeignKey("compatibility_reports.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_body", sa.String(10), nullable=False),
        sa.Column("partner_body", sa.String(10), nullable=False),
        sa.Column("aspect_type", sa.String(15), nullable=False),
        sa.Column("orb", sa.Float, nullable=False),
    )

    op.create_table(
        "subscriptions",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("user_id", sa.Uuid(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("product_id", sa.String(255), nullable=True),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("source", sa.String(30), nullable=False, server_default="dev_manual"),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_subscriptions_user_id", "subscriptions", ["user_id"])


def downgrade() -> None:
    op.drop_table("subscriptions")
    op.drop_table("synastry_aspects")
    op.drop_table("compatibility_reports")
    op.drop_table("forecast_scores")
    op.drop_table("daily_personal_forecasts")
    op.drop_table("partners")
    op.drop_table("daily_generic_horoscopes")
    op.drop_table("daily_astrology_data")
    op.drop_table("natal_aspects")
    op.drop_table("natal_planets")
    op.drop_table("natal_charts")
    op.drop_table("birth_profiles")
    op.drop_table("users")
