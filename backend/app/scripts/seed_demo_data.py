"""
Seed demo data for development and manual testing.

Usage:
    python -m app.scripts.seed_demo_data

Creates:
    - 3 user accounts (applicant, officer, admin)
    - 5 sample loan applications in various states
"""
import asyncio
import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings
from app.core.security import hash_password
from app.models.user import User
from app.models.application import LoanApplication


DEMO_USERS = [
    {
        "email": "applicant@demo.com",
        "full_name": "Alex Johnson",
        "password": "Demo@1234",
        "role": "applicant",
    },
    {
        "email": "officer@demo.com",
        "full_name": "Sarah Mitchell",
        "password": "Demo@1234",
        "role": "officer",
    },
    {
        "email": "admin@demo.com",
        "full_name": "Mike Thompson",
        "password": "Demo@1234",
        "role": "admin",
    },
]

DEMO_APPLICATIONS = [
    {
        "loan_type": "personal",
        "requested_amount": 25000,
        "loan_purpose": "debt_consolidation",
        "term_months": 36,
        "status": "submitted",
        "annual_income": 85000,
        "employment_status": "employed",
        "employer_name": "Acme Corp",
        "years_employed": 4.0,
        "credit_score": 720,
        "monthly_debt_payments": 800,
        "housing_status": "renting",
        "monthly_housing_payment": 1500,
    },
    {
        "loan_type": "auto",
        "requested_amount": 32000,
        "loan_purpose": "vehicle_purchase",
        "term_months": 60,
        "status": "under_review",
        "annual_income": 72000,
        "employment_status": "employed",
        "employer_name": "Tech Solutions Inc",
        "years_employed": 2.5,
        "credit_score": 685,
        "monthly_debt_payments": 400,
        "housing_status": "renting",
        "monthly_housing_payment": 1200,
    },
    {
        "loan_type": "personal",
        "requested_amount": 15000,
        "loan_purpose": "home_improvement",
        "term_months": 48,
        "status": "approved",
        "annual_income": 95000,
        "employment_status": "employed",
        "employer_name": "FinTech Ventures",
        "years_employed": 7.0,
        "credit_score": 760,
        "monthly_debt_payments": 500,
        "housing_status": "own_with_mortgage",
        "monthly_housing_payment": 2100,
    },
    {
        "loan_type": "business",
        "requested_amount": 75000,
        "loan_purpose": "business_expansion",
        "term_months": 60,
        "status": "declined",
        "annual_income": 45000,
        "employment_status": "self_employed",
        "employer_name": "Johnson Consulting LLC",
        "years_employed": 1.5,
        "credit_score": 620,
        "monthly_debt_payments": 1200,
        "housing_status": "renting",
        "monthly_housing_payment": 900,
    },
    {
        "loan_type": "personal",
        "requested_amount": 10000,
        "loan_purpose": "medical_expenses",
        "term_months": 24,
        "status": "submitted",
        "annual_income": 62000,
        "employment_status": "employed",
        "employer_name": "City Hospital",
        "years_employed": 3.0,
        "credit_score": 700,
        "monthly_debt_payments": 300,
        "housing_status": "renting",
        "monthly_housing_payment": 1100,
    },
]


async def seed(session: AsyncSession) -> None:
    print("Seeding demo data...")

    # Create users
    applicant_id = None
    for user_data in DEMO_USERS:
        result = await session.execute(select(User).where(User.email == user_data["email"]))
        existing = result.scalar_one_or_none()
        if existing:
            print(f"  User {user_data['email']} already exists — skipping.")
            if user_data["role"] == "applicant":
                applicant_id = existing.id
            continue

        user = User(
            email=user_data["email"],
            full_name=user_data["full_name"],
            hashed_password=hash_password(user_data["password"]),
            role=user_data["role"],
        )
        session.add(user)
        await session.flush()
        await session.refresh(user)

        if user_data["role"] == "applicant":
            applicant_id = user.id

        print(f"  Created user: {user_data['email']} ({user_data['role']})")

    if not applicant_id:
        print("  ERROR: Could not find applicant user ID.")
        return

    # Create applications
    for app_data in DEMO_APPLICATIONS:
        app = LoanApplication(
            applicant_id=applicant_id,
            **app_data,
        )
        session.add(app)
        print(f"  Created application: {app_data['loan_type']} ${app_data['requested_amount']:,} [{app_data['status']}]")

    await session.commit()
    print("\nSeed complete!")
    print("\nDemo credentials:")
    print("  Applicant: applicant@demo.com / Demo@1234")
    print("  Officer:   officer@demo.com   / Demo@1234")
    print("  Admin:     admin@demo.com     / Demo@1234")


async def main() -> None:
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    session_factory = async_sessionmaker(bind=engine, expire_on_commit=False)

    async with session_factory() as session:
        await seed(session)

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
