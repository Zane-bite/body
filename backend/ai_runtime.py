import os
from typing import Any, Optional

from openai import OpenAI

from database import SessionLocal
from models import AISetting


class AIConfigError(Exception):
    pass


PROVIDER_OPTIONS = [
    {
        "value": "deepseek",
        "label": "DeepSeek 官方",
        "default_base_url": "https://api.deepseek.com",
        "requires_base_url": False,
        "models": ["deepseek-chat", "deepseek-reasoner"],
    },
    {
        "value": "openai",
        "label": "OpenAI 官方",
        "default_base_url": "https://api.openai.com/v1",
        "requires_base_url": False,
        "models": ["gpt-4o-mini", "gpt-4.1-mini", "gpt-4.1"],
    },
    {
        "value": "openai_compatible",
        "label": "OpenAI 兼容接口",
        "default_base_url": "",
        "requires_base_url": True,
        "models": [],
    },
]

PROVIDER_META = {item["value"]: item for item in PROVIDER_OPTIONS}


def mask_api_key(api_key: Optional[str]) -> str:
    if not api_key:
        return ""
    if len(api_key) <= 8:
        return "*" * len(api_key)
    return f"{api_key[:4]}{'*' * max(4, len(api_key) - 8)}{api_key[-4:]}"


def normalize_base_url(provider: str, base_url: Optional[str]) -> str:
    base_url = (base_url or "").strip().rstrip("/")
    if provider == "deepseek":
        return PROVIDER_META["deepseek"]["default_base_url"]
    if provider == "openai":
        return PROVIDER_META["openai"]["default_base_url"]
    return base_url


def validate_ai_payload(provider: str, api_key: str, model_name: str, base_url: Optional[str]) -> dict[str, str]:
    provider = (provider or "").strip()
    model_name = (model_name or "").strip()
    api_key = (api_key or "").strip()
    normalized_base_url = normalize_base_url(provider, base_url)

    if provider not in PROVIDER_META:
        raise AIConfigError("不支持的 AI 服务商")
    if not api_key:
        raise AIConfigError("API Key 不能为空")
    if not model_name:
        raise AIConfigError("模型名称不能为空")
    if PROVIDER_META[provider]["requires_base_url"] and not normalized_base_url:
        raise AIConfigError("当前服务商必须填写 Base URL")

    return {
        "provider": provider,
        "api_key": api_key,
        "model_name": model_name,
        "base_url": normalized_base_url,
    }


def _serialize_config(config: dict[str, Any]) -> dict[str, Any]:
    return {
        "provider": config["provider"],
        "model_name": config["model_name"],
        "base_url": config.get("base_url", ""),
        "source": config["source"],
        "api_key_configured": bool(config.get("api_key")),
        "api_key_masked": mask_api_key(config.get("api_key")),
    }


def get_db_ai_setting() -> Optional[AISetting]:
    db = SessionLocal()
    try:
        return db.query(AISetting).order_by(AISetting.id.asc()).first()
    finally:
        db.close()


def resolve_ai_config() -> dict[str, Any]:
    setting = get_db_ai_setting()
    if setting and setting.api_key and setting.model_name:
        return {
            "provider": setting.provider,
            "model_name": setting.model_name,
            "base_url": normalize_base_url(setting.provider, setting.base_url),
            "api_key": setting.api_key,
            "source": "database",
        }

    env_api_key = (os.environ.get("DEEPSEEK_API_KEY") or "").strip()
    if env_api_key:
        return {
            "provider": "deepseek",
            "model_name": (os.environ.get("AI_MODEL") or "deepseek-chat").strip(),
            "base_url": normalize_base_url("deepseek", None),
            "api_key": env_api_key,
            "source": "environment",
        }

    raise AIConfigError("未配置 AI 接入参数，请先在“AI 设置”页面填写 API Key 和模型")


def get_public_ai_config() -> dict[str, Any]:
    try:
        config = resolve_ai_config()
    except AIConfigError:
        config = {
            "provider": "deepseek",
            "model_name": "",
            "base_url": PROVIDER_META["deepseek"]["default_base_url"],
            "api_key": "",
            "source": "none",
        }
    data = _serialize_config(config)
    data["provider_options"] = PROVIDER_OPTIONS
    return data


def save_ai_config(provider: str, api_key: str, model_name: str, base_url: Optional[str]) -> dict[str, Any]:
    payload = validate_ai_payload(provider, api_key, model_name, base_url)
    db = SessionLocal()
    try:
        setting = db.query(AISetting).order_by(AISetting.id.asc()).first()
        if not setting:
            setting = AISetting(**payload)
            db.add(setting)
        else:
            setting.provider = payload["provider"]
            setting.api_key = payload["api_key"]
            setting.model_name = payload["model_name"]
            setting.base_url = payload["base_url"]
        db.commit()
    finally:
        db.close()
    return get_public_ai_config()


def build_client() -> tuple[OpenAI, dict[str, Any]]:
    config = resolve_ai_config()
    client = OpenAI(api_key=config["api_key"], base_url=config["base_url"] or None)
    return client, config


def test_ai_config(provider: str, api_key: str, model_name: str, base_url: Optional[str]) -> dict[str, Any]:
    payload = validate_ai_payload(provider, api_key, model_name, base_url)
    client = OpenAI(api_key=payload["api_key"], base_url=payload["base_url"] or None)
    resp = client.chat.completions.create(
        model=payload["model_name"],
        messages=[{"role": "user", "content": "请只回复 OK"}],
        max_tokens=20,
        temperature=0,
    )
    content = (resp.choices[0].message.content or "").strip()
    return {
        "ok": True,
        "provider": payload["provider"],
        "model_name": payload["model_name"],
        "base_url": payload["base_url"],
        "reply_preview": content[:100],
    }


def test_current_ai_config() -> dict[str, Any]:
    client, config = build_client()
    resp = client.chat.completions.create(
        model=config["model_name"],
        messages=[{"role": "user", "content": "请只回复 OK"}],
        max_tokens=20,
        temperature=0,
    )
    content = (resp.choices[0].message.content or "").strip()
    return {
        "ok": True,
        "provider": config["provider"],
        "model_name": config["model_name"],
        "base_url": config["base_url"],
        "reply_preview": content[:100],
    }
