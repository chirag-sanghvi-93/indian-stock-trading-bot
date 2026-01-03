import json
from typing import Any, Dict, Optional, Union, List

import requests
from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session

from app.crud.base import CRUDBase
from app.models.user import User
from app.models.smartapi_stock_watchlist import SmartapiStockWatchlist
from app.schemas.smartapi_stock_watchlist import (
    SmartapiStockWatchlistCreate,
    SmartapiStockWatchlistUpdate,
)
from app.utils import get_redis_conn, RedisKeys, AccountLink


class CRUDSmartapiStockWatchlist(
    CRUDBase[
        SmartapiStockWatchlist,
        SmartapiStockWatchlistCreate,
        SmartapiStockWatchlistUpdate,
    ]
):
    def manage_watchlist(
        self, obj_in: SmartapiStockWatchlist, integration_details
    ) -> None:
        username = integration_details["username"]
        host = AccountLink[username].value
        redis_conn = get_redis_conn(host)

        try:
            redis_conn.hdel("stock_watchlist", *redis_conn.hgetall("stock_watchlist").keys())
        except Exception:
            pass
        redis_conn.hset(RedisKeys.STOCK_WATCHLIST.value, obj_in["symbol"], json.dumps(obj_in))
        redis_conn.hdel("trade", obj_in["symbol"])

    def get_multi(
        self, db: Session, *, current_user: User
    ) -> Optional[List[SmartapiStockWatchlist]]:
        return db.query(SmartapiStockWatchlist).filter_by(user_id=current_user.id).all()

    def get_by_symbol(
        self, db: Session, *, symbol: str
    ) -> Optional[SmartapiStockWatchlist]:
        return db.query(SmartapiStockWatchlist).filter_by(symbol=symbol).first()

    def create(
        self, db: Session, *, obj_in: SmartapiStockWatchlist, current_user: User
    ) -> SmartapiStockWatchlist:
        if isinstance(obj_in, dict):
            update_data = obj_in
        else:
            update_data = obj_in.dict(exclude_unset=True)
        update_data["user_id"] = current_user.id
        from app import crud

        smartapi_integration = crud.smartapi_integration.get_by_user(
            db, current_user=current_user
        )
        self.manage_watchlist(update_data, smartapi_integration[0])
        return super().create(db, obj_in=update_data, current_user=current_user)

    def update(
        self,
        db: Session,
        *,
        db_obj: SmartapiStockWatchlist,
        obj_in: Union[SmartapiStockWatchlistUpdate, Dict[str, Any]],
        current_user: User
    ) -> SmartapiStockWatchlist:
        if isinstance(obj_in, dict):
            update_data = obj_in
        else:
            update_data = obj_in.dict(exclude_unset=True)

        res = requests.get(
            "https://margincalculator.angelbroking.com/OpenAPI_File/files/OpenAPIScripMaster.json"
        )
        ticker_details = res.json()
        data = list(
            filter(lambda x: update_data["symbol"] == x["symbol"], ticker_details)
        )
        print(data)
        update_data["exchange_type"] = data[0]["exch_seg"]
        res = super().update(
            db=db, db_obj=db_obj, obj_in=update_data, current_user=current_user
        )
        from app import crud

        smartapi_integration = crud.smartapi_integration.get_by_user(
            db, current_user=current_user
        )
        self.manage_watchlist(update_data, smartapi_integration[0])

        # from app.smartapi_services import (
        #     StockStreaming,
        #     OrderAPI,
        #     get_all_available_tickers
        # )
        # instrument_list = get_all_available_tickers()
        # watchlist = db.query(SmartapiStockWatchlist).filter_by(user_id=current_user.id).filter_by(is_active=True).all()
        # order_obj = OrderAPI(instrument_list)
        # for symbol_details in watchlist:
        #     strategy = order_obj.get_strategy(symbol_details.symbol, symbol_details.price)
        #     print(strategy)
        #     if strategy == "BUY":
        #         order_id = order_obj.place_order(order_obj.token_lookup(order_obj.instrument_list, symbol_details.symbol),
        #                                          "BUY", 1, order_obj.last_traded_price(symbol_details.symbol))
        #         order_ids.append({"BUY": order_id})
        #         print(order_ids)

        #     elif strategy == "SELL":
        #         order_id = order_obj.place_order(order_obj.token_lookup(order_obj.instrument_list, symbol_details.symbol),
        #                                          "SELL", 2, order_obj.last_traded_price(symbol_details.symbol))
        #         order_ids.append({"SELL": order_id})
        #         print(order_ids)

        return res

    def remove(
        self, db: Session, *, id: int, current_user: User
    ) -> SmartapiStockWatchlist:
        obj = db.query(self.model).get(id)
        db.delete(obj)
        db.commit()
        # Delete obj from redis
        from app import crud

        smartapi_integration = crud.smartapi_integration.get_by_user(
            db, current_user=current_user
        )
        username = smartapi_integration[0]["username"]
        host = AccountLink[username].value
        redis_conn = get_redis_conn(host)

        redis_conn.hdel(RedisKeys.STOCK_WATCHLIST.value, obj.symbol)
        return obj


smartapi_stock_watchlist = CRUDSmartapiStockWatchlist(SmartapiStockWatchlist)
