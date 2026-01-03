from typing import Optional

from pydantic import BaseModel, EmailStr


# Shared properties
class SmartapiStockWatchlistBase(BaseModel):
    symbol: Optional[str] = None
    qty: Optional[int] = None
    price: Optional[float] = None
    is_active: Optional[bool] = False
    short_selling: Optional[bool] = False
    exchange_type: Optional[str] = "NSE"


# Properties to receive via API on creation
class SmartapiStockWatchlistCreate(SmartapiStockWatchlistBase):
    symbol: str
    qty: int
    price: float


# Properties to receive via API on update
class SmartapiStockWatchlistUpdate(SmartapiStockWatchlistBase):
    pass


class SmartapiStockWatchlistInDBBase(SmartapiStockWatchlistBase):
    id: Optional[int] = None

    class Config:
        orm_mode = True


# Additional properties to return via API
class SmartapiStockWatchlist(SmartapiStockWatchlistInDBBase):
    pass
