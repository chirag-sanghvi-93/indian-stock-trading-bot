import json
from typing import Any, Dict, Optional, Union, List

from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session

from app.crud.base import CRUDBase
from app.models.user import User
from app.models.smartapi_integration import SmartapiIntegration
from app.schemas.smartapi_integration import (
    SmartAPIIntegrationCreate,
    SmartAPIIntegrationUpdate,
)

from app.utils import get_redis_conn, RedisKeys, AccountLink


class CRUDSmartapiIntegration(
    CRUDBase[SmartapiIntegration, SmartAPIIntegrationCreate, SmartAPIIntegrationUpdate]
):

    def manage_account_integration(self, obj_in: SmartapiIntegration) -> None:
        host = AccountLink[obj_in["username"]].value
        redis_conn = get_redis_conn(host)
        redis_conn.hset(RedisKeys.ACCOUNT_INTEGRATION.value, json.dumps(obj_in))

    def get_by_api_key(
        self, api_key: str, db: Session, *, current_user: User
    ) -> Optional[SmartapiIntegration]:
        integration_obj = (
            db.query(SmartapiIntegration).filter_by(api_key=api_key).first()
        )
        if not integration_obj:
            return {}
        integrations = {
            "name": integration_obj.name,
            "email": integration_obj.email,
            "id": integration_obj.id,
            "api_key": integration_obj.api_key,
            "username": integration_obj.username,
            "pin": integration_obj.pin,
            "token": integration_obj.token,
        }

        return integrations

    def get_by_user(
        self, db: Session, *, current_user: User
    ) -> Optional[List[SmartapiIntegration]]:
        integration_obj = (
            db.query(SmartapiIntegration).filter_by(user_id=current_user.id).all()
        )
        if not integration_obj:
            return []
        integrations = []
        for obj in integration_obj:
            integrations.append(
                {
                    "name": obj.name,
                    "email": obj.email,
                    "id": obj.id,
                    "api_key": obj.api_key,
                    "username": obj.username,
                    "pin": obj.pin,
                    "token": obj.token,
                }
            )

        return integrations

    def create(
        self, db: Session, *, obj_in: SmartAPIIntegrationCreate, current_user: User
    ) -> SmartapiIntegration:
        if isinstance(obj_in, dict):
            update_data = obj_in
        else:
            update_data = obj_in.dict(exclude_unset=True)
        update_data["user_id"] = current_user.id
        # self.manage_account_integration(update_data)
        return super().create(db, obj_in=update_data, current_user=current_user)

    # def update(
    #     self, db: Session, *, db_obj: User, obj_in: Union[SmartAPIIntegrationUpdate, Dict[str, Any]]
    # ) -> User:
    #     if isinstance(obj_in, dict):
    #         update_data = obj_in
    #     else:
    #         update_data = obj_in.dict(exclude_unset=True)
    #     return super().update(db, db_obj=db_obj, obj_in=update_data)


smartapi_integration = CRUDSmartapiIntegration(SmartapiIntegration)
