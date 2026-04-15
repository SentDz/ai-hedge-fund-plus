from __future__ import annotations

from typing import List, Optional

from sqlalchemy.orm import Session

from app.backend.database.models import CustomModel, CustomModelEndpoint


class CustomModelRepository:
    """CRUD operations for custom OpenAI-compatible endpoints and models."""

    def __init__(self, db: Session):
        self.db = db

    # Endpoint operations
    def list_endpoints(self, include_inactive: bool = True) -> List[CustomModelEndpoint]:
        query = self.db.query(CustomModelEndpoint)
        if not include_inactive:
            query = query.filter(CustomModelEndpoint.is_active.is_(True))
        return query.order_by(CustomModelEndpoint.created_at.desc()).all()

    def get_endpoint(self, endpoint_id: int) -> Optional[CustomModelEndpoint]:
        return self.db.query(CustomModelEndpoint).filter(CustomModelEndpoint.id == endpoint_id).first()

    def create_endpoint(
        self,
        *,
        name: str,
        provider_label: str,
        base_url: str,
        api_key: str | None,
        description: str | None,
        headers: dict | None,
        is_active: bool,
    ) -> CustomModelEndpoint:
        endpoint = CustomModelEndpoint(
            name=name,
            provider_label=provider_label,
            base_url=base_url,
            api_key=api_key,
            description=description,
            headers=headers,
            is_active=is_active,
        )
        self.db.add(endpoint)
        self.db.commit()
        self.db.refresh(endpoint)
        return endpoint

    def update_endpoint(
        self,
        endpoint_id: int,
        *,
        name: str | None = None,
        provider_label: str | None = None,
        base_url: str | None = None,
        api_key: str | None = None,
        description: str | None = None,
        headers: dict | None = None,
        is_active: bool | None = None,
    ) -> Optional[CustomModelEndpoint]:
        endpoint = self.get_endpoint(endpoint_id)
        if not endpoint:
            return None

        if name is not None:
            endpoint.name = name
        if provider_label is not None:
            endpoint.provider_label = provider_label
        if base_url is not None:
            endpoint.base_url = base_url
        if api_key is not None:
            endpoint.api_key = api_key
        if description is not None:
            endpoint.description = description
        if headers is not None:
            endpoint.headers = headers
        if is_active is not None:
            endpoint.is_active = is_active

        self.db.commit()
        self.db.refresh(endpoint)
        return endpoint

    def delete_endpoint(self, endpoint_id: int) -> bool:
        endpoint = self.get_endpoint(endpoint_id)
        if not endpoint:
            return False

        self.db.query(CustomModel).filter(CustomModel.endpoint_id == endpoint_id).delete()
        self.db.delete(endpoint)
        self.db.commit()
        return True

    # Model operations
    def list_models_for_endpoint(self, endpoint_id: int, include_inactive: bool = True) -> List[CustomModel]:
        query = self.db.query(CustomModel).filter(CustomModel.endpoint_id == endpoint_id)
        if not include_inactive:
            query = query.filter(CustomModel.is_active.is_(True))
        return query.order_by(CustomModel.display_name.asc()).all()

    def get_model(self, model_id: int) -> Optional[CustomModel]:
        return self.db.query(CustomModel).filter(CustomModel.id == model_id).first()

    def create_model(
        self,
        *,
        endpoint_id: int,
        display_name: str,
        model_name: str,
        supports_json_mode: bool,
        is_active: bool,
    ) -> CustomModel:
        model = CustomModel(
            endpoint_id=endpoint_id,
            display_name=display_name,
            model_name=model_name,
            supports_json_mode=supports_json_mode,
            is_active=is_active,
        )
        self.db.add(model)
        self.db.commit()
        self.db.refresh(model)
        return model

    def update_model(
        self,
        model_id: int,
        *,
        display_name: str | None = None,
        model_name: str | None = None,
        supports_json_mode: bool | None = None,
        is_active: bool | None = None,
    ) -> Optional[CustomModel]:
        model = self.get_model(model_id)
        if not model:
            return None

        if display_name is not None:
            model.display_name = display_name
        if model_name is not None:
            model.model_name = model_name
        if supports_json_mode is not None:
            model.supports_json_mode = supports_json_mode
        if is_active is not None:
            model.is_active = is_active

        self.db.commit()
        self.db.refresh(model)
        return model

    def delete_model(self, model_id: int) -> bool:
        model = self.get_model(model_id)
        if not model:
            return False

        self.db.delete(model)
        self.db.commit()
        return True

    def list_active_models(self) -> List[tuple[CustomModel, CustomModelEndpoint]]:
        return (
            self.db.query(CustomModel, CustomModelEndpoint)
            .join(CustomModelEndpoint, CustomModel.endpoint_id == CustomModelEndpoint.id)
            .filter(CustomModel.is_active.is_(True), CustomModelEndpoint.is_active.is_(True))
            .order_by(CustomModelEndpoint.name.asc(), CustomModel.display_name.asc())
            .all()
        )

    def get_runtime_model(self, model_id: int) -> Optional[tuple[CustomModel, CustomModelEndpoint]]:
        return (
            self.db.query(CustomModel, CustomModelEndpoint)
            .join(CustomModelEndpoint, CustomModel.endpoint_id == CustomModelEndpoint.id)
            .filter(
                CustomModel.id == model_id,
                CustomModel.is_active.is_(True),
                CustomModelEndpoint.is_active.is_(True),
            )
            .first()
        )
