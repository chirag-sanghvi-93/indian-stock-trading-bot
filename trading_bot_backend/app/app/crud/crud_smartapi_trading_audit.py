from typing import Any, Dict, Optional, Union, List

from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session
import redis

from app.crud.base import CRUDBase
from app.models.user import User
from app.models.smartapi_trading_audit import SmartapiTradingAudit
from app.models.smartapi_stock_watchlist import SmartapiStockWatchlist
from app.schemas.smartapi_trading_audit import (
    SmartapiTradingAuditCreate,
    SmartapiTradingAuditUpdate,
)

order_ids = []


class CRUDSmartapiTradingAuditlist(
    CRUDBase[
        SmartapiTradingAudit, SmartapiTradingAuditCreate, SmartapiTradingAuditUpdate
    ]
):
    def get_multi(
        self, db: Session, *, current_user: User
    ) -> Optional[List[SmartapiTradingAudit]]:
        return db.query(SmartapiTradingAudit).filter_by(user_id=current_user.id).all()

    def get_by_symbol(
        self, db: Session, *, symbol: str
    ) -> Optional[SmartapiTradingAudit]:
        return db.query(SmartapiTradingAudit).filter_by(symbol=symbol).first()

    def create(self, db: Session, *, current_user: User) -> Dict[str, Any]:
        def get_redis_conn() -> redis.Redis:
            return redis.Redis(host="localhost", port=6379, db=1)

        redis_conn = get_redis_conn()
        redis_conn.set(f"TRADINING_INITIATED", "True")

        return {"msg": "Monitoring started successfully."}


smartapi_trading_audit = CRUDSmartapiTradingAuditlist(SmartapiTradingAudit)
