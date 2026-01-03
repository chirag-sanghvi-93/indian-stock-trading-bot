from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Column, Integer, String
from sqlalchemy.orm import relationship

from app.db.base_class import Base, BaseMixin

if TYPE_CHECKING:
    from .user import User  # noqa: F401


class SmartapiIntegration(Base, BaseMixin):
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    email = Column(String, index=True)
    api_key = Column(String, index=True)
    username = Column(String, index=True)
    pin = Column(String)
    token = Column(String)
    user_id = Column(Integer, ForeignKey("user.id"))
    # user = relationship("User", back_populates="smartapi_integration")
