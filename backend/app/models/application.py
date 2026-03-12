import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class LoanApplication(Base):
    __tablename__ = "loan_applications"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    applicant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # Loan details
    loan_type: Mapped[str] = mapped_column(
        Enum("personal", "auto", "mortgage", "business", name="loan_type"),
        nullable=False,
    )
    requested_amount: Mapped[float] = mapped_column(Float, nullable=False)
    loan_purpose: Mapped[str] = mapped_column(String(100), nullable=False)
    term_months: Mapped[int] = mapped_column(Integer, nullable=False)
    # Application status
    status: Mapped[str] = mapped_column(
        Enum(
            "draft", "submitted", "under_review", "approved", "declined", "withdrawn",
            name="application_status",
        ),
        nullable=False,
        default="submitted",
    )
    # Applicant financial snapshot
    annual_income: Mapped[float] = mapped_column(Float, nullable=False)
    employment_status: Mapped[str] = mapped_column(String(50), nullable=False)
    employer_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    years_employed: Mapped[float | None] = mapped_column(Float, nullable=True)
    credit_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    monthly_debt_payments: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    housing_status: Mapped[str | None] = mapped_column(String(50), nullable=True)
    monthly_housing_payment: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    # Officer review
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    officer_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    # Relationships
    decision: Mapped["CreditDecision | None"] = relationship(  # noqa: F821
        "CreditDecision", back_populates="application", uselist=False, lazy="select"
    )
    documents: Mapped[list["Document"]] = relationship(  # noqa: F821
        "Document", back_populates="application", lazy="select"
    )


class CreditDecision(Base):
    __tablename__ = "credit_decisions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    application_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("loan_applications.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    ai_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    recommendation: Mapped[str | None] = mapped_column(String(20), nullable=True)
    risk_level: Mapped[str | None] = mapped_column(String(20), nullable=True)
    decision_explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    key_risk_factors: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON
    key_strengths: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON
    model_used: Mapped[str | None] = mapped_column(String(100), nullable=True)
    processing_time_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    application: Mapped["LoanApplication"] = relationship(
        "LoanApplication", back_populates="decision"
    )


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    application_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("loan_applications.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    document_type: Mapped[str] = mapped_column(
        Enum("pay_stub", "tax_return", "bank_statement", "id_document", "other", name="document_type"),
        nullable=False,
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    status: Mapped[str] = mapped_column(
        Enum("uploaded", "processing", "extracted", "failed", name="document_status"),
        nullable=False,
        default="uploaded",
    )
    extracted_fields: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON
    confidence_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    discrepancies: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    application: Mapped["LoanApplication"] = relationship(
        "LoanApplication", back_populates="documents"
    )
