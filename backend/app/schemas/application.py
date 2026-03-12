import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class ApplicantFinancialInfo(BaseModel):
    annual_income: float = Field(gt=0, description="Annual income in USD")
    employment_status: str = Field(description="employed | self_employed | unemployed | retired")
    employer_name: Optional[str] = Field(default=None, max_length=255)
    years_employed: Optional[float] = Field(default=None, ge=0)
    credit_score: Optional[int] = Field(default=None, ge=300, le=850)
    monthly_debt_payments: float = Field(default=0.0, ge=0)
    housing_status: Optional[str] = Field(default=None)
    monthly_housing_payment: float = Field(default=0.0, ge=0)

    @field_validator("employment_status")
    @classmethod
    def validate_employment_status(cls, v: str) -> str:
        allowed = {"employed", "self_employed", "unemployed", "retired", "part_time"}
        if v not in allowed:
            raise ValueError(f"employment_status must be one of {allowed}")
        return v


class LoanApplicationCreate(BaseModel):
    loan_type: str = Field(description="personal | auto | mortgage | business")
    requested_amount: float = Field(gt=0, le=10_000_000)
    loan_purpose: str = Field(min_length=3, max_length=100)
    term_months: int = Field(gt=0, le=360)
    applicant: ApplicantFinancialInfo

    @field_validator("loan_type")
    @classmethod
    def validate_loan_type(cls, v: str) -> str:
        allowed = {"personal", "auto", "mortgage", "business"}
        if v not in allowed:
            raise ValueError(f"loan_type must be one of {allowed}")
        return v


class LoanApplicationUpdate(BaseModel):
    status: Optional[str] = None
    officer_notes: Optional[str] = None

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        allowed = {"draft", "submitted", "under_review", "approved", "declined", "withdrawn"}
        if v not in allowed:
            raise ValueError(f"status must be one of {allowed}")
        return v


class OfficerDecisionRequest(BaseModel):
    decision: str = Field(description="approved | declined | under_review")
    officer_notes: Optional[str] = Field(default=None, max_length=2000)

    @field_validator("decision")
    @classmethod
    def validate_decision(cls, v: str) -> str:
        allowed = {"approved", "declined", "under_review"}
        if v not in allowed:
            raise ValueError(f"decision must be one of {allowed}")
        return v


class LoanApplicationResponse(BaseModel):
    id: uuid.UUID
    applicant_id: uuid.UUID
    loan_type: str
    requested_amount: float
    loan_purpose: str
    term_months: int
    status: str
    annual_income: float
    employment_status: str
    employer_name: Optional[str]
    years_employed: Optional[float]
    credit_score: Optional[int]
    monthly_debt_payments: float
    housing_status: Optional[str]
    monthly_housing_payment: float
    reviewed_by: Optional[uuid.UUID]
    officer_notes: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class LoanApplicationListResponse(BaseModel):
    items: list[LoanApplicationResponse]
    total: int
    page: int
    page_size: int
