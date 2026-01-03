from typing import Any, List

from fastapi import APIRouter, Body, Depends, HTTPException
from fastapi.encoders import jsonable_encoder
from pydantic.networks import EmailStr
from sqlalchemy.orm import Session

from app import crud, models, schemas
from app.api import deps
from app.core.config import settings
from app.utils import send_new_account_email


router = APIRouter()


@router.get("/", response_model=List[schemas.SmartAPIIntegration])
def read_smartapi_integration(
    db: Session = Depends(deps.get_db),
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Retrieve Smartapi integration
    """
    smartapi_integrations = crud.smartapi_integration.get_by_user(
        db, current_user=current_user
    )
    return smartapi_integrations


@router.get("/{api_key}", response_model=schemas.SmartAPIIntegration)
def read_smartapi_integration(
    api_key: str,
    db: Session = Depends(deps.get_db),
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Retrieve Smartapi integration
    """
    smartapi_integrations = crud.smartapi_integration.get_by_api_key(
        api_key, db, current_user=current_user
    )
    return smartapi_integrations


@router.post("/", response_model=schemas.SmartAPIIntegration)
def integrate_smartapi_app(
    *,
    db: Session = Depends(deps.get_db),
    smartapi_integration_in: schemas.SmartAPIIntegrationCreate,
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Integrate Smartapi for algo trading.
    """
    smartapi_integration = crud.smartapi_integration.get_by_user(
        db, current_user=current_user
    )
    # if smartapi_integration:
    #     raise HTTPException(
    #         status_code=400,
    #         detail="Smartapi is already integrated for the current user in the system.",
    #     )
    smartapi_integration = crud.smartapi_integration.create(
        db, obj_in=smartapi_integration_in, current_user=current_user
    )
    return smartapi_integration


@router.put("/", response_model=schemas.SmartAPIIntegration)
def update_smartapi_app(
    *,
    db: Session = Depends(deps.get_db),
    smartapi_integration_in: schemas.SmartAPIIntegrationUpdate,
    current_user: models.User = Depends(deps.get_current_active_superuser),
) -> Any:
    """
    Update smartapi app information.
    """
    smartapi_integration = crud.smartapi_integration.get_by_user(
        db, current_user=current_user
    )
    if not smartapi_integration:
        raise HTTPException(
            status_code=404,
            detail="Smart API app is not integrated.",
        )
    user = crud.smartapi_integration.update(
        db, db_obj=user, obj_in=smartapi_integration_in, current_user=current_user
    )
    return user


@router.delete("/{id}", response_model=schemas.SmartAPIIntegration)
def delete_smartapi_app(
    *,
    id: int,
    db: Session = Depends(deps.get_db),
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Delete SmartAPI Integration.
    """
    smartapi_integration = crud.smartapi_integration.get_by_user(
        db, current_user=current_user
    )
    if not smartapi_integration:
        raise HTTPException(status_code=404, detail="SmartApi app not found!")

    smartapi_integration = crud.smartapi_integration.remove(db=db, id=id)
    return smartapi_integration
