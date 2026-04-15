from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.backend.database import get_db
from app.backend.models.schemas import (
    CustomModelCreateRequest,
    CustomModelEndpointCreateRequest,
    CustomModelEndpointResponse,
    CustomModelEndpointTestRequest,
    CustomModelEndpointTestResponse,
    CustomModelEndpointUpdateRequest,
    CustomModelEndpointWithModelsResponse,
    CustomModelResponse,
    CustomModelUpdateRequest,
    ErrorResponse,
)
from app.backend.repositories.custom_model_repository import CustomModelRepository
from app.backend.services.custom_model_service import custom_model_service


router = APIRouter(prefix="/custom-models", tags=["custom-models"])


@router.get(
    "/endpoints",
    response_model=list[CustomModelEndpointWithModelsResponse],
    responses={500: {"model": ErrorResponse, "description": "Internal server error"}},
)
async def list_custom_model_endpoints(include_inactive: bool = True, db: Session = Depends(get_db)):
    try:
        endpoints = custom_model_service.list_endpoints_with_models(db, include_inactive=include_inactive)
        return [CustomModelEndpointWithModelsResponse.model_validate(endpoint) for endpoint in endpoints]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list custom model endpoints: {str(e)}")


@router.post(
    "/endpoints",
    response_model=CustomModelEndpointResponse,
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
)
async def create_custom_model_endpoint(request: CustomModelEndpointCreateRequest, db: Session = Depends(get_db)):
    try:
        repo = CustomModelRepository(db)
        endpoint = repo.create_endpoint(
            name=request.name,
            provider_label=request.provider_label,
            base_url=custom_model_service.normalize_base_url(request.base_url),
            api_key=request.api_key,
            description=request.description,
            headers=custom_model_service.normalize_headers(request.headers),
            is_active=request.is_active,
        )
        return CustomModelEndpointResponse.model_validate(endpoint)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create custom model endpoint: {str(e)}")


@router.put(
    "/endpoints/{endpoint_id}",
    response_model=CustomModelEndpointResponse,
    responses={404: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
)
async def update_custom_model_endpoint(
    endpoint_id: int,
    request: CustomModelEndpointUpdateRequest,
    db: Session = Depends(get_db),
):
    try:
        repo = CustomModelRepository(db)
        endpoint = repo.update_endpoint(
            endpoint_id,
            name=request.name,
            provider_label=request.provider_label,
            base_url=custom_model_service.normalize_base_url(request.base_url) if request.base_url else None,
            api_key=request.api_key,
            description=request.description,
            headers=custom_model_service.normalize_headers(request.headers) if request.headers is not None else None,
            is_active=request.is_active,
        )
        if not endpoint:
            raise HTTPException(status_code=404, detail="Custom model endpoint not found")
        return CustomModelEndpointResponse.model_validate(endpoint)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update custom model endpoint: {str(e)}")


@router.delete(
    "/endpoints/{endpoint_id}",
    responses={404: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
)
async def delete_custom_model_endpoint(endpoint_id: int, db: Session = Depends(get_db)):
    try:
        repo = CustomModelRepository(db)
        success = repo.delete_endpoint(endpoint_id)
        if not success:
            raise HTTPException(status_code=404, detail="Custom model endpoint not found")
        return {"message": "Custom model endpoint deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete custom model endpoint: {str(e)}")


@router.post(
    "/endpoints/{endpoint_id}/test",
    response_model=CustomModelEndpointTestResponse,
    responses={404: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
)
async def test_custom_model_endpoint(
    endpoint_id: int,
    request: CustomModelEndpointTestRequest,
    db: Session = Depends(get_db),
):
    try:
        repo = CustomModelRepository(db)
        endpoint = repo.get_endpoint(endpoint_id)
        if not endpoint:
            raise HTTPException(status_code=404, detail="Custom model endpoint not found")
        result = await custom_model_service.test_endpoint(endpoint, model_name=request.model_name)
        return CustomModelEndpointTestResponse(**result)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to test custom model endpoint: {str(e)}")


@router.post(
    "/endpoints/{endpoint_id}/models",
    response_model=CustomModelResponse,
    responses={404: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
)
async def create_custom_model(
    endpoint_id: int,
    request: CustomModelCreateRequest,
    db: Session = Depends(get_db),
):
    try:
        repo = CustomModelRepository(db)
        endpoint = repo.get_endpoint(endpoint_id)
        if not endpoint:
            raise HTTPException(status_code=404, detail="Custom model endpoint not found")

        model = repo.create_model(
            endpoint_id=endpoint_id,
            display_name=request.display_name,
            model_name=request.model_name,
            supports_json_mode=request.supports_json_mode,
            is_active=request.is_active,
        )
        payload = custom_model_service.build_model_payload(model, endpoint)
        payload["created_at"] = model.created_at
        payload["updated_at"] = model.updated_at
        payload["is_active"] = model.is_active
        return CustomModelResponse.model_validate(payload)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create custom model: {str(e)}")


@router.put(
    "/models/{model_id}",
    response_model=CustomModelResponse,
    responses={404: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
)
async def update_custom_model(
    model_id: int,
    request: CustomModelUpdateRequest,
    db: Session = Depends(get_db),
):
    try:
        repo = CustomModelRepository(db)
        model = repo.update_model(
            model_id,
            display_name=request.display_name,
            model_name=request.model_name,
            supports_json_mode=request.supports_json_mode,
            is_active=request.is_active,
        )
        if not model:
            raise HTTPException(status_code=404, detail="Custom model not found")

        endpoint = repo.get_endpoint(model.endpoint_id)
        payload = custom_model_service.build_model_payload(model, endpoint)
        payload["created_at"] = model.created_at
        payload["updated_at"] = model.updated_at
        payload["is_active"] = model.is_active
        return CustomModelResponse.model_validate(payload)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update custom model: {str(e)}")


@router.delete(
    "/models/{model_id}",
    responses={404: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
)
async def delete_custom_model(model_id: int, db: Session = Depends(get_db)):
    try:
        repo = CustomModelRepository(db)
        success = repo.delete_model(model_id)
        if not success:
            raise HTTPException(status_code=404, detail="Custom model not found")
        return {"message": "Custom model deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete custom model: {str(e)}")
