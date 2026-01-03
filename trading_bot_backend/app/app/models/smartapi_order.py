from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Column, Integer, String, Float, Boolean
from sqlalchemy.orm import relationship

from app.db.base_class import Base, BaseMixin

if TYPE_CHECKING:
    from .user import User # noqa: F401


class SmartapiOrder(Base, BaseMixin):
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("user.id"))
    variety = Column(String, index=True)
    tradingsymbol = Column(String, index=True)
    symboltoken = Column(String, index=True)
    transactiontype = Column(String, index=True)
    exchange = Column(String, index=True)
    ordertype = Column(String, index=True)
    producttype = Column(String, index=True)
    duration = Column(String, index=True)
    quantity = Column(Float, index=True)
    is_cancelled = Column(Boolean, index=True)
    smartapi_order_response = Column(String)
    smartapi_order_cancelled_response = Column(String)
