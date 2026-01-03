from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Column, Integer, String, Float, Boolean
from sqlalchemy.orm import relationship

from app.db.base_class import Base, BaseMixin

if TYPE_CHECKING:
    from .user import User # noqa: F401


class SmartapiTradingAudit(Base, BaseMixin):
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("user.id"))
    symbol = Column(String, index=True)
    task = Column(String, index=True)
    comment = Column(String, index=True)

    # user = relationship("User", back_populates="smartapi_integration")
