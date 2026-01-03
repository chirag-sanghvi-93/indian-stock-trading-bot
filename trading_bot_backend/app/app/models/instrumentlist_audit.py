from typing import TYPE_CHECKING

from sqlalchemy import Column, Integer, DateTime, String

from app.db.base_class import Base, BaseMixin


class SmartapiInstrumentListAudit(Base, BaseMixin):
    id = Column(Integer, primary_key=True, index=True)
    start_time = Column(DateTime)
    end_time = Column(DateTime)
    total_records = Column(Integer)

    # user = relationship("User", back_populates="smartapi_integration")
