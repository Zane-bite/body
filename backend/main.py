from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"))

from database import SessionLocal, init_db
from auth_utils import get_user_from_token
from ai_runtime import get_public_ai_config
from routers import persons, extract, opinions, reports, export, ai_settings, auth, network

app = FastAPI(title="大模型辅助人物资料库系统", version="1.0.0")

PUBLIC_API_PATHS = {
    "/api/health",
    "/api/auth/login",
    "/api/auth/register",
}


@app.middleware("http")
async def require_api_authentication(request: Request, call_next):
    """Protect API routes at the server boundary, not only in the browser UI."""
    if (
        request.method == "OPTIONS"
        or not request.url.path.startswith("/api/")
        or request.url.path in PUBLIC_API_PATHS
    ):
        return await call_next(request)

    authorization = request.headers.get("Authorization", "")
    if not authorization.startswith("Bearer "):
        return JSONResponse(status_code=401, content={"detail": "未提供有效的登录凭证"})

    db = SessionLocal()
    try:
        request.state.user = get_user_from_token(db, authorization[7:].strip())
    except HTTPException as exc:
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})
    finally:
        db.close()
    return await call_next(request)

cors_origins = [
    origin.strip()
    for origin in os.environ.get("CORS_ORIGINS", "*").split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins or ["*"],
    allow_credentials="*" not in cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(persons.router)
app.include_router(extract.router)
app.include_router(opinions.router)
app.include_router(reports.router)
app.include_router(export.router)
app.include_router(ai_settings.router)
app.include_router(auth.router)
app.include_router(network.router)

@app.on_event("startup")
def startup():
    init_db()


@app.get("/api/health")
def healthcheck():
    ai_config = get_public_ai_config()
    return {
        "status": "ok",
        "database_url": "sqlite" if os.environ.get("DATABASE_URL", "sqlite:///./persons.db").startswith("sqlite") else "external",
        "ai_configured": ai_config["api_key_configured"] and bool(ai_config["model_name"]),
        "ai_model": ai_config["model_name"] or None,
        "ai_provider": ai_config["provider"],
        "ai_config_source": ai_config["source"],
    }


# Serve frontend static files if built
frontend_dist = os.path.join(os.path.dirname(__file__), "..", "frontend", "dist")
if os.path.exists(frontend_dist):
    app.mount("/assets", StaticFiles(directory=os.path.join(frontend_dist, "assets")), name="assets")

    @app.get("/")
    def serve_frontend():
        return FileResponse(os.path.join(frontend_dist, "index.html"))

    @app.get("/{path:path}")
    def serve_spa(path: str):
        if path.startswith("api/"):
            raise HTTPException(status_code=404, detail="接口不存在")
        index = os.path.join(frontend_dist, "index.html")
        return FileResponse(index, headers={"Cache-Control": "no-cache"})

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
