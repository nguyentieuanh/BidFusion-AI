"""Seed demo data: VNPT-IT company profile + 5 tenders into the database."""
import asyncio
import json
from datetime import date, datetime, timezone
from pathlib import Path

from app.core.database import async_session_factory
from app.core.security import hash_password
from app.dal.company_dal import CompanyDAL
from app.dal.tender_dal import TenderDAL
from app.dal.user_dal import UserDAL
from app.models.capability import (
    Certification,
    Contract,
    Equipment,
    Financial,
    Partner,
    Personnel,
)
from app.models.tender import TenderStatus
from app.models.user import UserRole, UserStatus

DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data_demo"


def load_json(path: str) -> dict | list:
    with open(DATA_DIR / path, encoding="utf-8") as f:
        return json.load(f)


def parse_date(s: str | None) -> date | None:
    if not s:
        return None
    return date.fromisoformat(s)


def parse_datetime(s: str | None) -> datetime | None:
    if not s:
        return None
    return datetime.fromisoformat(s)


async def seed() -> None:
    async with async_session_factory() as session:
        # 1. Create company
        company_dal = CompanyDAL(session)
        profile = load_json("company/company_profile.json")

        existing = await company_dal.get_by_tax_code(profile["tax_code"])
        if existing:
            print(f"Company '{existing.name}' already exists, skipping seed.")
            return

        company = await company_dal.create(
            name=profile["company_name"],
            short_name=profile["short_name"],
            tax_code=profile["tax_code"],
            address=profile["address"],
            phone=profile["phone"],
            email=profile["email"],
            website=profile["website"],
            representative=profile["representative"],
            representative_title=profile["representative_title"],
            established_date=parse_date(profile["established_date"]),
            charter_capital=profile["charter_capital"],
            industry=profile["industry"],
            parent_company=profile["parent_company"],
            description=profile["description"],
        )
        company_id = company.id
        print(f"Created company: {company.name} ({company_id})")

        # 2. Create demo user linked to company
        user_dal = UserDAL(session)
        demo_user = await user_dal.get_by_email("demo@vnpt-it.vn")
        if not demo_user:
            demo_user = await user_dal.create(
                email="demo@vnpt-it.vn",
                username="vnpt_demo",
                hashed_password=hash_password("Demo1234"),
                full_name="Trần Minh Đức (Demo)",
                role=UserRole.MEMBER,
                status=UserStatus.ACTIVE,
                company_id=company_id,
            )
            print(f"Created demo user: {demo_user.email}")

        # Link admin to company too
        admin = await user_dal.get_by_email("admin@bidfusion.ai")
        if admin and not admin.company_id:
            await user_dal.update(admin.id, company_id=company_id)
            print("Linked admin to VNPT-IT company")

        # 3. Seed contracts
        contracts_data = load_json("company/contracts.json")
        for c in contracts_data:
            obj = Contract(
                company_id=company_id,
                contract_name=c["contract_name"],
                contract_number=c.get("contract_number"),
                client_name=c.get("client"),
                contract_value=c.get("value"),
                scope=c.get("scope"),
                signed_date=parse_date(c.get("signed_date")),
                completion_date=parse_date(c.get("completion_date")),
                status=c.get("status", "completed"),
                acceptance_note=c.get("acceptance_note"),
                relevant_keywords=c.get("relevant_keywords"),
                description=c.get("scope"),
            )
            session.add(obj)
        print(f"Seeded {len(contracts_data)} contracts")

        # 4. Seed personnel
        personnel_data = load_json("company/personnel.json")
        for p in personnel_data:
            obj = Personnel(
                company_id=company_id,
                full_name=p["full_name"],
                position=p.get("position"),
                certifications=p.get("certifications"),
                cert_expiry=p.get("cert_expiry"),
                years_experience=p.get("experience_years"),
                education=p.get("education"),
                projects_participated=p.get("projects_participated"),
                availability=p.get("availability", "available"),
                qualification=", ".join(p.get("certifications", [])),
            )
            session.add(obj)
        print(f"Seeded {len(personnel_data)} personnel")

        # 5. Seed financials
        financials_data = load_json("company/financials.json")
        for f in financials_data:
            obj = Financial(
                company_id=company_id,
                year=f["year"],
                revenue=f.get("annual_revenue"),
                profit=f.get("profit_before_tax"),
                equity=f.get("equity"),
                total_assets=f.get("total_assets"),
                audited=f.get("audited", False),
                auditor=f.get("auditor"),
            )
            session.add(obj)
        print(f"Seeded {len(financials_data)} financial records")

        # 6. Seed certifications
        certs_data = load_json("company/certifications.json")
        for c in certs_data:
            obj = Certification(
                company_id=company_id,
                cert_name=c["name"],
                issuer=c.get("issuer"),
                issue_date=parse_date(c.get("issued_date")),
                expiry_date=parse_date(c.get("expiry_date")),
                scope=c.get("scope"),
                status=c.get("status", "valid"),
                description=c.get("description"),
            )
            session.add(obj)
        print(f"Seeded {len(certs_data)} certifications")

        # 7. Seed partners
        partners_data = load_json("company/partners.json")
        for p in partners_data:
            obj = Partner(
                company_id=company_id,
                partner_name=p["partner_name"],
                partnership_type=p.get("relationship"),
                capability=p.get("capability"),
                cooperation_since=p.get("cooperation_since"),
                cooperation_history=p.get("cooperation_history"),
                description=p.get("capability"),
            )
            session.add(obj)
        print(f"Seeded {len(partners_data)} partners")

        # 8. Seed equipment
        equip_data = load_json("company/equipment.json")
        for e in equip_data:
            obj = Equipment(
                company_id=company_id,
                equipment_name=e["type"],
                quantity=e.get("quantity"),
                status_label=e.get("status"),
                description=e.get("description"),
            )
            session.add(obj)
        print(f"Seeded {len(equip_data)} equipment")

        # 9. Seed tenders
        tenders_data = load_json("tenders/all_tenders.json")
        for t in tenders_data:
            tender = await TenderDAL(session).create(
                title=t["tender_name"],
                description=t.get("scope_description"),
                tender_code=t.get("tender_code"),
                estimated_value=t.get("estimated_value"),
                procuring_entity=t.get("procuring_entity"),
                procuring_entity_address=t.get("procuring_entity_address"),
                procurement_method=t.get("procurement_method"),
                selection_procedure=t.get("selection_procedure"),
                evaluation_method=t.get("evaluation_method"),
                funding_source=t.get("funding_source"),
                publish_date=datetime.now(timezone.utc),
                submission_deadline=parse_datetime(t.get("submission_deadline")),
                contract_duration_days=int(t["contract_duration"].split()[0]) if t.get("contract_duration") else None,
                bid_security_amount=t.get("bid_security_amount"),
                technical_weight=t.get("technical_weight"),
                price_weight=t.get("price_weight"),
                minimum_technical_score=t.get("minimum_technical_score"),
                warranty_period=t.get("warranty_period"),
                status=TenderStatus.OPEN,
                raw_data=t,
                company_id=company_id,
                created_by=demo_user.id,
            )
            print(f"  Tender: {tender.title[:60]}... ({tender.tender_code})")

        print(f"Seeded {len(tenders_data)} tenders")

        await session.commit()
        print("\nDemo data seeded successfully!")


if __name__ == "__main__":
    asyncio.run(seed())
