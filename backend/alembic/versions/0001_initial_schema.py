"""Initial schema

Revision ID: 0001
Revises:
Create Date: 2026-03-11 00:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── user_role enum ──────────────────────────────────────────
    user_role = postgresql.ENUM("applicant", "officer", "admin", name="user_role")
    user_role.create(op.get_bind(), checkfirst=True)

    # ── users ───────────────────────────────────────────────────
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(255), nullable=False),
        sa.Column("hashed_password", sa.String(255), nullable=False),
        sa.Column(
            "role",
            postgresql.ENUM("applicant", "officer", "admin", name="user_role", create_type=False),
            nullable=False,
            server_default="applicant",
        ),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    # ── loan_type, application_status enums ─────────────────────
    loan_type = postgresql.ENUM("personal", "auto", "mortgage", "business", name="loan_type")
    loan_type.create(op.get_bind(), checkfirst=True)

    app_status = postgresql.ENUM(
        "draft", "submitted", "under_review", "approved", "declined", "withdrawn",
        name="application_status",
    )
    app_status.create(op.get_bind(), checkfirst=True)

    # ── loan_applications ────────────────────────────────────────
    op.create_table(
        "loan_applications",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("applicant_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("loan_type", postgresql.ENUM("personal", "auto", "mortgage", "business", name="loan_type", create_type=False), nullable=False),
        sa.Column("requested_amount", sa.Float, nullable=False),
        sa.Column("loan_purpose", sa.String(100), nullable=False),
        sa.Column("term_months", sa.Integer, nullable=False),
        sa.Column(
            "status",
            postgresql.ENUM("draft", "submitted", "under_review", "approved", "declined", "withdrawn", name="application_status", create_type=False),
            nullable=False,
            server_default="submitted",
        ),
        sa.Column("annual_income", sa.Float, nullable=False),
        sa.Column("employment_status", sa.String(50), nullable=False),
        sa.Column("employer_name", sa.String(255), nullable=True),
        sa.Column("years_employed", sa.Float, nullable=True),
        sa.Column("credit_score", sa.Integer, nullable=True),
        sa.Column("monthly_debt_payments", sa.Float, nullable=False, server_default="0"),
        sa.Column("housing_status", sa.String(50), nullable=True),
        sa.Column("monthly_housing_payment", sa.Float, nullable=False, server_default="0"),
        sa.Column("reviewed_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("officer_notes", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_loan_applications_applicant_id", "loan_applications", ["applicant_id"])

    # ── credit_decisions ─────────────────────────────────────────
    op.create_table(
        "credit_decisions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("application_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("loan_applications.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("ai_score", sa.Integer, nullable=True),
        sa.Column("recommendation", sa.String(20), nullable=True),
        sa.Column("risk_level", sa.String(20), nullable=True),
        sa.Column("decision_explanation", sa.Text, nullable=True),
        sa.Column("key_risk_factors", sa.Text, nullable=True),
        sa.Column("key_strengths", sa.Text, nullable=True),
        sa.Column("model_used", sa.String(100), nullable=True),
        sa.Column("processing_time_ms", sa.Integer, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_credit_decisions_application_id", "credit_decisions", ["application_id"])

    # ── document_type, document_status enums ─────────────────────
    doc_type = postgresql.ENUM("pay_stub", "tax_return", "bank_statement", "id_document", "other", name="document_type")
    doc_type.create(op.get_bind(), checkfirst=True)

    doc_status = postgresql.ENUM("uploaded", "processing", "extracted", "failed", name="document_status")
    doc_status.create(op.get_bind(), checkfirst=True)

    # ── documents ────────────────────────────────────────────────
    op.create_table(
        "documents",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("application_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("loan_applications.id", ondelete="CASCADE"), nullable=False),
        sa.Column("document_type", postgresql.ENUM("pay_stub", "tax_return", "bank_statement", "id_document", "other", name="document_type", create_type=False), nullable=False),
        sa.Column("filename", sa.String(255), nullable=False),
        sa.Column("file_path", sa.String(500), nullable=False),
        sa.Column("status", postgresql.ENUM("uploaded", "processing", "extracted", "failed", name="document_status", create_type=False), nullable=False, server_default="uploaded"),
        sa.Column("extracted_fields", sa.Text, nullable=True),
        sa.Column("confidence_score", sa.Float, nullable=True),
        sa.Column("discrepancies", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_documents_application_id", "documents", ["application_id"])


def downgrade() -> None:
    op.drop_table("documents")
    op.drop_table("credit_decisions")
    op.drop_table("loan_applications")
    op.drop_table("users")

    for enum_name in ["document_status", "document_type", "application_status", "loan_type", "user_role"]:
        op.execute(f"DROP TYPE IF EXISTS {enum_name}")
