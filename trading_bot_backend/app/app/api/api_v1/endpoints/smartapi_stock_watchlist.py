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


@router.get("/", response_model=List[schemas.SmartapiStockWatchlist])
def read_smartapi_stock_watchlist(
    db: Session = Depends(deps.get_db),
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Retrieve Smartapi Stock Watchlist
    """
    smartapi_stock_watchlist = crud.smartapi_stock_watchlist.get_multi(
        db, current_user=current_user
    )
    return smartapi_stock_watchlist


@router.post("/", response_model=schemas.SmartapiStockWatchlist)
def smartapi_stock_watchlist(
    *,
    db: Session = Depends(deps.get_db),
    smartapi_stock_watchlist_in: schemas.SmartapiStockWatchlistCreate,
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Add Smartapi Stock Watchlist for algo trading.
    """
    smartapi_stock_watchlist = crud.smartapi_stock_watchlist.get_by_symbol(
        db, symbol=smartapi_stock_watchlist_in.symbol
    )
    if smartapi_stock_watchlist:
        raise HTTPException(
            status_code=400,
            detail="Provided symbol already exists.",
        )
    smartapi_stock_watchlist = crud.smartapi_stock_watchlist.create(
        db, obj_in=smartapi_stock_watchlist_in, current_user=current_user
    )
    return smartapi_stock_watchlist


@router.put("/", response_model=schemas.SmartapiStockWatchlist)
def update_smartapi_app(
    *,
    db: Session = Depends(deps.get_db),
    smartapi_stock_watchlist_in: schemas.SmartapiStockWatchlist,
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Update Smartapi Stock Watchlist.
    """
    smartapi_stock_watchlist = crud.smartapi_stock_watchlist.get(
        db, id=smartapi_stock_watchlist_in.id
    )
    if not smartapi_stock_watchlist:
        raise HTTPException(
            status_code=404,
            detail="Smart API app is not integrated.",
        )
    smartapi_stock_watchlist = crud.smartapi_stock_watchlist.update(
        db,
        db_obj=smartapi_stock_watchlist,
        obj_in=smartapi_stock_watchlist_in,
        current_user=current_user,
    )
    return smartapi_stock_watchlist


@router.delete("/{id}", response_model=schemas.Msg)
def delete_smartapi_app(
    *,
    id: int,
    db: Session = Depends(deps.get_db),
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    Delete SmartAPI Stock Watchlist.
    """
    smartapi_stock_watchlist = crud.smartapi_stock_watchlist.get(db, id=id)
    if not smartapi_stock_watchlist:
        raise HTTPException(status_code=404, detail="SmartApi app not found!")

    smartapi_stock_watchlist = crud.smartapi_stock_watchlist.remove(
        db=db,
        id=smartapi_stock_watchlist.id,
        current_user=current_user,
    )
    return {"msg": "Stock Delected successfully from watchlist"}
