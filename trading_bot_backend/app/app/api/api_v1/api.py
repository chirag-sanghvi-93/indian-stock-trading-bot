from fastapi import APIRouter

from app.api.api_v1.endpoints import (
    login,
    users,
    utils,
    smartapi_integration,
    smartapi_stock_watchlist,
    smartapi_trading,
)

api_router = APIRouter()
api_router.include_router(login.router, tags=["login"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
# api_router.include_router(utils.router, prefix="/utils", tags=["utils"])
api_router.include_router(smartapi_integration.router, prefix="/smartapi_integration", tags=["smartapi_integration"])
api_router.include_router(smartapi_stock_watchlist.router, prefix="/smartapi_stock_watchlist", tags=["smartapi_stock_watchlist"])
api_router.include_router(smartapi_trading.router, prefix="/smartapi_trading", tags=["smartapi_trading"])
