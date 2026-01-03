from typing import Optional

from pydantic import BaseModel, EmailStr


# Shared properties
class SmartAPIIntegrationBase(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    api_key: Optional[str] = None
    username: Optional[str] = None
    pin: Optional[str] = None
    token: Optional[str] = None
    user_id: Optional[int] = None


# Properties to receive via API on creation
class SmartAPIIntegrationCreate(SmartAPIIntegrationBase):
    name: str
    email: EmailStr
    api_key: str
    username: str
    pin: str
    token: str
    user_id: Optional[int] = None


# Properties to receive via API on update
class SmartAPIIntegrationUpdate(SmartAPIIntegrationBase):
    pass


class SmartAPIIntegrationInDBBase(SmartAPIIntegrationBase):
    id: Optional[int] = None

    class Config:
        orm_mode = True


# Additional properties to return via API
class SmartAPIIntegration(SmartAPIIntegrationInDBBase):
    pass
