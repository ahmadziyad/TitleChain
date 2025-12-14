"""Property API routes"""

from fastapi import APIRouter, HTTPException, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
import uuid
from datetime import datetime
import structlog

from src.api.schemas import PropertyCreateRequest, PropertyResponse, ErrorResponse
from src.infrastructure.database import get_db_session
from src.infrastructure.db_models import PropertyModel
from src.repositories.property_repository import PropertyRepository

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/properties", tags=["properties"])


@router.post(
    "",
    response_model=PropertyResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        400: {"model": ErrorResponse},
    }
)
async def create_property(
    request: PropertyCreateRequest,
    session: AsyncSession = Depends(get_db_session)
):
    """
    Create a new property record.
    
    This endpoint creates a property that can have documents uploaded to it.
    
    Requirement 15.1: Implement property creation endpoint
    """
    logger.info(
        "property_creation_started",
        jurisdiction=request.jurisdiction,
        parcel_number=request.parcel_number
    )
    
    property_repo = PropertyRepository(session)
    
    # Check if parcel number already exists
    if request.parcel_number:
        existing = await property_repo.get_by_parcel_number(request.parcel_number)
        if existing:
            logger.warning(
                "property_already_exists",
                parcel_number=request.parcel_number
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Property with parcel number {request.parcel_number} already exists"
            )
    
    # Create property
    property_id = str(uuid.uuid4())
    property_model = PropertyModel(
        property_id=property_id,
        legal_description=request.legal_description,
        jurisdiction=request.jurisdiction,
        address_street=request.address_street,
        address_city=request.address_city,
        address_state=request.address_state,
        address_zip_code=request.address_zip_code,
        address_country=request.address_country,
        parcel_number=request.parcel_number,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    
    try:
        created_property = await property_repo.create(property_model)
    except Exception as e:
        logger.error("property_creation_failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create property"
        )
    
    logger.info(
        "property_created",
        property_id=property_id,
        jurisdiction=request.jurisdiction
    )
    
    return PropertyResponse(
        property_id=created_property.property_id,
        legal_description=created_property.legal_description,
        jurisdiction=created_property.jurisdiction,
        address_street=created_property.address_street,
        address_city=created_property.address_city,
        address_state=created_property.address_state,
        address_zip_code=created_property.address_zip_code,
        address_country=created_property.address_country,
        parcel_number=created_property.parcel_number,
        current_owner_id=created_property.current_owner_id,
        created_at=created_property.created_at,
        updated_at=created_property.updated_at
    )


@router.get(
    "/{property_id}",
    response_model=PropertyResponse,
    responses={
        404: {"model": ErrorResponse},
    }
)
async def get_property(
    property_id: str,
    session: AsyncSession = Depends(get_db_session)
):
    """
    Get property by ID.
    
    Requirement 15.1: Implement property retrieval endpoint
    """
    property_repo = PropertyRepository(session)
    property_record = await property_repo.get_by_property_id(property_id)
    
    if not property_record:
        logger.warning("property_not_found", property_id=property_id)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Property {property_id} not found"
        )
    
    return PropertyResponse(
        property_id=property_record.property_id,
        legal_description=property_record.legal_description,
        jurisdiction=property_record.jurisdiction,
        address_street=property_record.address_street,
        address_city=property_record.address_city,
        address_state=property_record.address_state,
        address_zip_code=property_record.address_zip_code,
        address_country=property_record.address_country,
        parcel_number=property_record.parcel_number,
        current_owner_id=property_record.current_owner_id,
        created_at=property_record.created_at,
        updated_at=property_record.updated_at
    )
