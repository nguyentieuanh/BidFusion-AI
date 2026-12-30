import uuid

from fastapi import APIRouter

from app.core.exceptions import NotFoundException
from app.dal.capability_dal import (
    CertificationDAL,
    ContractDAL,
    EquipmentDAL,
    FinancialDAL,
    PartnerDAL,
    PersonnelDAL,
)
from app.dal.company_dal import CompanyDAL
from app.dependencies import CurrentUser, DBSession
from app.schemas.company import (
    CertificationResponse,
    CompanyCapabilityResponse,
    CompanyCreate,
    CompanyResponse,
    ContractResponse,
    EquipmentResponse,
    FinancialResponse,
    PartnerResponse,
    PersonnelResponse,
)

router = APIRouter()


@router.get("", response_model=list[CompanyResponse])
async def list_companies(session: DBSession, current_user: CurrentUser) -> list[CompanyResponse]:
    dal = CompanyDAL(session)
    companies = await dal.get_all()
    return [CompanyResponse.model_validate(c) for c in companies]


@router.get("/{company_id}", response_model=CompanyResponse)
async def get_company(
    company_id: uuid.UUID, session: DBSession, current_user: CurrentUser
) -> CompanyResponse:
    dal = CompanyDAL(session)
    company = await dal.get_by_id(company_id)
    if not company:
        raise NotFoundException("Công ty không tồn tại")
    return CompanyResponse.model_validate(company)


@router.post("", response_model=CompanyResponse, status_code=201)
async def create_company(
    data: CompanyCreate, session: DBSession, current_user: CurrentUser
) -> CompanyResponse:
    dal = CompanyDAL(session)
    company = await dal.create(**data.model_dump(exclude_none=True))
    await session.commit()
    return CompanyResponse.model_validate(company)


@router.get("/{company_id}/capabilities", response_model=CompanyCapabilityResponse)
async def get_company_capabilities(
    company_id: uuid.UUID, session: DBSession, current_user: CurrentUser
) -> CompanyCapabilityResponse:
    company_dal = CompanyDAL(session)
    company = await company_dal.get_by_id(company_id)
    if not company:
        raise NotFoundException("Công ty không tồn tại")

    contracts = await ContractDAL(session).get_by_company(company_id)
    personnel = await PersonnelDAL(session).get_by_company(company_id)
    financials = await FinancialDAL(session).get_by_company(company_id)
    certifications = await CertificationDAL(session).get_by_company(company_id)
    partners = await PartnerDAL(session).get_by_company(company_id)
    equipment = await EquipmentDAL(session).get_by_company(company_id)

    return CompanyCapabilityResponse(
        company=CompanyResponse.model_validate(company),
        contracts=[ContractResponse.model_validate(c) for c in contracts],
        personnel=[PersonnelResponse.model_validate(p) for p in personnel],
        financials=[FinancialResponse.model_validate(f) for f in financials],
        certifications=[CertificationResponse.model_validate(c) for c in certifications],
        partners=[PartnerResponse.model_validate(p) for p in partners],
        equipment=[EquipmentResponse.model_validate(e) for e in equipment],
    )
