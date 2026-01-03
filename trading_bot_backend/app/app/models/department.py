from typing import TYPE_CHECKING

from sqlalchemy import Column, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.db.base_class import Base, BaseMixin

if TYPE_CHECKING:
    from .organisation import Organisation  # noqa: F401
    from .jobopening import JobOpening # noqa: F401
    from .employee import Employee # noqa: F401

class Department(Base, BaseMixin):
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    organisation_id = Column(Integer, ForeignKey("organisation.id"))
    organisation = relationship("Organisation", back_populates="departments")
    openings = relationship("JobOpening", back_populates="department")
    employees = relationship("Employee", back_populates="department")