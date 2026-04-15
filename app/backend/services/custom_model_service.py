from __future__ import annotations

from typing import Any, Dict, List, Optional

import httpx
from sqlalchemy.orm import Session

from app.backend.database import SessionLocal
from app.backend.repositories.custom_model_repository import CustomModelRepository


class CustomModelService:
    """Business logic for custom OpenAI-compatible endpoints and models."""

    def __init__(self, db: Session | None = None):
        self.db = db

    @staticmethod
    def normalize_base_url(base_url: str) -> str:
        return base_url.rstrip("/")

    @staticmethod
    def normalize_headers(headers: Optional[Dict[str, str]]) -> Dict[str, str]:
        return {
            str(key): str(value)
            for key, value in (headers or {}).items()
            if key and value is not None
        }

    @staticmethod
    def build_model_payload(model, endpoint) -> Dict[str, Any]:
        return {
            "id": model.id,
            "display_name": model.display_name,
            "model_name": model.model_name,
            "provider": endpoint.provider_label or endpoint.name,
            "source_type": "custom",
            "endpoint_id": endpoint.id,
            "endpoint_name": endpoint.name,
            "supports_json_mode": bool(model.supports_json_mode),
        }

    def _get_repository(self, db: Session | None = None) -> CustomModelRepository:
        session = db or self.db
        if session is None:
            raise RuntimeError("Database session is required")
        return CustomModelRepository(session)

    def list_language_models(self, db: Session) -> List[Dict[str, Any]]:
        repo = self._get_repository(db)
        return [self.build_model_payload(model, endpoint) for model, endpoint in repo.list_active_models()]

    def list_endpoints_with_models(self, db: Session, include_inactive: bool = True) -> List[Dict[str, Any]]:
        repo = self._get_repository(db)
        endpoints = repo.list_endpoints(include_inactive=include_inactive)
        result = []
        for endpoint in endpoints:
            models = repo.list_models_for_endpoint(endpoint.id, include_inactive=include_inactive)
            result.append(
                {
                    "id": endpoint.id,
                    "name": endpoint.name,
                    "provider_label": endpoint.provider_label,
                    "base_url": endpoint.base_url,
                    "api_key": endpoint.api_key,
                    "description": endpoint.description,
                    "headers": endpoint.headers,
                    "is_active": endpoint.is_active,
                    "created_at": endpoint.created_at,
                    "updated_at": endpoint.updated_at,
                    "models": [
                        {
                            "id": model.id,
                            "endpoint_id": endpoint.id,
                            "endpoint_name": endpoint.name,
                            "display_name": model.display_name,
                            "model_name": model.model_name,
                            "provider": endpoint.provider_label or endpoint.name,
                            "source_type": "custom",
                            "supports_json_mode": bool(model.supports_json_mode),
                            "is_active": model.is_active,
                            "created_at": model.created_at,
                            "updated_at": model.updated_at,
                        }
                        for model in models
                    ],
                }
            )
        return result

    async def test_endpoint(self, endpoint, model_name: str | None = None) -> Dict[str, Any]:
        base_url = self.normalize_base_url(endpoint.base_url)
        headers = self.normalize_headers(endpoint.headers)
        if endpoint.api_key:
            headers.setdefault("Authorization", f"Bearer {endpoint.api_key}")

        models_url = f"{base_url}/models"
        timeout = httpx.Timeout(15.0, connect=10.0)

        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.get(models_url, headers=headers)
                response.raise_for_status()
                data = response.json()
        except httpx.HTTPStatusError as exc:
            return {
                "success": False,
                "message": f"Endpoint returned HTTP {exc.response.status_code}.",
                "available_models": None,
            }
        except httpx.HTTPError as exc:
            return {
                "success": False,
                "message": f"Failed to connect to endpoint: {str(exc)}",
                "available_models": None,
            }
        except ValueError:
            return {
                "success": False,
                "message": "Endpoint did not return a valid JSON response.",
                "available_models": None,
            }

        raw_models = data.get("data", []) if isinstance(data, dict) else []
        available_models = [
            item.get("id")
            for item in raw_models
            if isinstance(item, dict) and item.get("id")
        ]

        if model_name and model_name not in available_models:
            return {
                "success": False,
                "message": f"Connected, but model '{model_name}' was not found on the endpoint.",
                "available_models": available_models,
            }

        if model_name:
            message = f"Connection successful. Model '{model_name}' is available."
        else:
            message = "Connection successful."

        return {
            "success": True,
            "message": message,
            "available_models": available_models,
        }

    @classmethod
    def get_runtime_model_config(cls, model_id: int) -> Optional[Dict[str, Any]]:
        db = SessionLocal()
        try:
            repo = CustomModelRepository(db)
            result = repo.get_runtime_model(model_id)
            if not result:
                return None

            model, endpoint = result
            return {
                "id": model.id,
                "display_name": model.display_name,
                "model_name": model.model_name,
                "provider": endpoint.provider_label or endpoint.name,
                "source_type": "custom",
                "supports_json_mode": bool(model.supports_json_mode),
                "base_url": cls.normalize_base_url(endpoint.base_url),
                "api_key": endpoint.api_key,
                "headers": cls.normalize_headers(endpoint.headers),
                "endpoint_id": endpoint.id,
                "endpoint_name": endpoint.name,
            }
        finally:
            db.close()


custom_model_service = CustomModelService()
