from typing import Any, Dict, Optional, Union

from sqlalchemy.orm import Session

from app.core.security import get_password_hash, verify_password
from app.crud.base import CRUDBase
from app.models.employee import Employee
from app.models.user import User
from app.models.applicant import Applicant
from app.schemas.employee import EmployeeCreate, EmployeeUpdate, EmployeeBasicData


class CRUDEmployee(CRUDBase[Employee, EmployeeCreate, EmployeeUpdate]):
    def get_by_phone_number(self, db: Session, *, phone_number: str) -> Optional[Employee]:

        db_obj = db.query(Employee).filter_by(phone_number=phone_number).first()

        response_dict = {
            'id': db_obj.id,
            'organisation_id': db_obj.organisation_id,
            'full_name': db_obj.user.full_name,
            'email': db_obj.user.email,
            'phone_number': db_obj.phone_number,
            'location_id': db_obj.location_id,
            'department_id': db_obj.department_id,
            'reports_to': db_obj.reporter.email if db_obj.reporter else None
        }

        return response_dict

    def get(self, db: Session, *, id: int) -> Optional[Employee]:

        db_obj = db.query(Employee).filter_by(id=id).first()

        response_dict = {
            'id': db_obj.id,
            'organisation_id': db_obj.organisation_id,
            'full_name': db_obj.user.full_name,
            'email': db_obj.user.email,
            'phone_number': db_obj.phone_number,
            'location_id': db_obj.location_id,
            'department_id': db_obj.department_id,
            'reports_to': db_obj.reporter.email if db_obj.reporter else None
        }

        return response_dict

    def get_by_email(self, db: Session, *, email: str) -> Optional[Employee]:

        user_obj = db.query(User).filter_by(email=email).first()
        db_obj = db.query(Employee).filter_by(user_id=user_obj.id).first()

        response_dict = {
            'id': db_obj.id,
            'organisation_id': db_obj.organisation_id,
            'full_name': db_obj.user.full_name,
            'email': db_obj.user.email,
            'phone_number': db_obj.phone_number,
            'location_id': db_obj.location_id,
            'department_id': db_obj.department_id,
            'reports_to': db_obj.reporter.email if db_obj.reporter else None
        }

        return response_dict

    def create(self, db: Session, *, obj_in: EmployeeCreate, current_user: User) -> EmployeeBasicData:
        # Create User
        user_obj = User(
            email=obj_in.email,
            hashed_password=get_password_hash(obj_in.password),
            full_name=obj_in.full_name,
            is_superuser=False,
        )
        db.add(user_obj)
        db.commit()
        db.refresh(user_obj)

        # Create Employee
        emp_obj = Employee(
            user_id=user_obj.id,
            phone_number=obj_in.phone_number,
            department_id=obj_in.department_id,
            location_id=obj_in.location_id,
            organisation_id=obj_in.organisation_id,
        )
        db.add(emp_obj)
        db.commit()
        db.refresh(emp_obj)

        return {'id': emp_obj.id,
            'full_name': user_obj.full_name,
            'password': obj_in.password,
            'email': obj_in.email}

    def is_emp_exists(self, db:Session, phone_number: str) -> bool:
        return True if \
            db.query(Employee).filter_by(phone_number=phone_number).first()\
            else False


employee = CRUDEmployee(Employee)
