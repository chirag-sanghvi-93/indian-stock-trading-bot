from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Column, Integer, String, Float, Boolean
from sqlalchemy.orm import relationship

from app.db.base_class import Base, BaseMixin

if TYPE_CHECKING:
    from .user import User  # noqa: F401


class SmartapiStockWatchlist(Base, BaseMixin):
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("user.id"))
    symbol = Column(String, index=True)
    exchange_type = Column(String, index=True)
    qty = Column(String, index=True)
    price = Column(Float, index=True)
    is_active = Column(Boolean, index=True)
    short_selling = Column(Boolean, index=True)

    # user = relationship("User", back_populates="smartapi_integration")
