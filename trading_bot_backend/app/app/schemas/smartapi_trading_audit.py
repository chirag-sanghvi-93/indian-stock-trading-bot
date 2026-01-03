from typing import Optional

from pydantic import BaseModel, EmailStr


# Shared properties
class SmartapiTradingAuditBase(BaseModel):
    symbol: Optional[str] = None
    task: Optional[str] = None
    comment: Optional[float] = None
    user_id: Optional[int] = None


# Properties to receive via API on creation
class SmartapiTradingAuditCreate(SmartapiTradingAuditBase):
    symbol: str
    task: str
    comment: str
    user_id: int

# Properties to receive via API on update
class SmartapiTradingAuditUpdate(SmartapiTradingAuditBase):
    pass


class SmartapiTradingAuditInDBBase(SmartapiTradingAuditBase):
    id: Optional[int] = None

    class Config:
        orm_mode = True


# Additional properties to return via API
class SmartapiTradingAudit(SmartapiTradingAuditInDBBase):
    pass
