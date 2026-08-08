from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

from ai_runtime import AIConfigError, get_public_ai_config, save_ai_config, test_ai_config, test_current_ai_config


router = APIRouter(prefix="/api/ai-settings", tags=["ai-settings"])


class AISettingsUpdateRequest(BaseModel):
    model_config = {"protected_namespaces": ()}
    provider: str
    api_key: str
    model_name: str
    base_url: Optional[str] = None


@router.get("/")
def get_ai_settings():
    return get_public_ai_config()


@router.put("/")
def update_ai_settings(data: AISettingsUpdateRequest):
    try:
        return save_ai_config(
            provider=data.provider,
            api_key=data.api_key,
            model_name=data.model_name,
            base_url=data.base_url,
        )
    except AIConfigError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/test")
def verify_ai_settings(data: AISettingsUpdateRequest):
    try:
        return test_ai_config(
            provider=data.provider,
            api_key=data.api_key,
            model_name=data.model_name,
            base_url=data.base_url,
        )
    except AIConfigError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"模型连通性测试失败：{str(e)}")


@router.post("/test-current")
def verify_current_ai_settings():
    try:
        return test_current_ai_config()
    except AIConfigError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"模型连通性测试失败：{str(e)}")
