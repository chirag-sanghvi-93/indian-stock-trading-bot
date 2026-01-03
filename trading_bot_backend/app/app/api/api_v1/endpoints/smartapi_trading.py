import json
from typing import Any, List, Optional
from datetime import datetime

from fastapi import APIRouter, Body, Depends, HTTPException
from fastapi.encoders import jsonable_encoder
from pydantic.networks import EmailStr
from sqlalchemy.orm import Session
import redis
import requests

from app import crud, models, schemas
from app.api import deps
from app.core.config import settings
from app.utils import send_new_account_email

router = APIRouter()


def get_redis_conn() -> redis.Redis:
    return redis.Redis(host="localhost", port=6379, db=1)


redis_conn = get_redis_conn()


@router.get("/initiate", response_model=schemas.Msg)
def initiate_trading(
    db: Session = Depends(deps.get_db),
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    To Start Algo trading
    """
    redis_conn.set(f"TRADINING_INITIATED", "True")
    # smartapi_integrations = crud.smartapi_integration.get_by_user(db, current_user=current_user)
    return {"msg": "Monitoring of Active Stocks has been intiated for trading"}


@router.get("/stop", response_model=schemas.Msg)
def initiate_trading(
    db: Session = Depends(deps.get_db),
    current_user: models.User = Depends(deps.get_current_active_user),
) -> Any:
    """
    To Stop Algo trading
    """

    redis_conn.set(f"TRADINING_INITIATED", "False")
    # smartapi_integrations = crud.smartapi_integration.get_by_user(db, current_user=current_user)
    return {"msg": "Monitoring of Active Stocks has been stopped for trading"}


# def get_label(details):
#     details["name"] details[""] {option.strike !== "-1.000000"? parseInt(parseInt(option.strike)/100): ""} {option.symbol.slice(-2) == "CE"? "Call": (option.symbol.slice(-2) == "PE")? "Put": ""}


@router.get("/get_ticker_details")
def initiate_trading(
    q: Optional[str] = None,
    db: Session = Depends(deps.get_db),
) -> Any:
    """
    To Get all Ticker Details
    """
    current_date = datetime.now().strftime("%Y%m%d")
    ticker_details = redis_conn.get(f"TickerDetails_{current_date}")
    if ticker_details is None:
        res = requests.get(
            "https://margincalculator.angelbroking.com/OpenAPI_File/files/OpenAPIScripMaster.json"
        )
        ticker_details = res.json()
        redis_conn.set(f"TickerDetails_{current_date}", json.dumps(ticker_details))

    else:
        ticker_details = json.loads(ticker_details)

    ticker_details = [
        details for details in ticker_details if details["exch_seg"] == "NFO"
    ]

    if q:
        queries = q.split(" ")
        ticker_details = list(
            filter(
                lambda x: all([qr.lower() in x["symbol"].lower() for qr in queries]),
                ticker_details,
            )
        )

    else:
        ticker_details = ticker_details[:20]

    # smartapi_integrations = crud.smartapi_integration.get_by_user(db, current_user=current_user)
    return {
        "msg": "Monitoring of Active Stocks has been stopped for trading",
        "ticker_details": ticker_details,
    }
