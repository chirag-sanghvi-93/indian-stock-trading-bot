from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Column, Integer, String
from sqlalchemy.orm import relationship

from app.db.base_class import Base, BaseMixin

if TYPE_CHECKING:
    from .user import User # noqa: F401


class SmartapiIntegration(Base):
    id = Column(Integer, primary_key=True, index=True)
    token = Column(String, index=True)
    symbol = Column(String, index=True)
    name = Column(String, index=True)
    expiry = Column(String, index=True)
    strike = Column(String, index=True)
    lotsize = Column(String, index=True)
    instrumenttype = Column(String, index=True)
    exch_seg = Column(String, index=True)
    tick_size = Column(String, index=True)
    