from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os

from database import init_db
from routers import persons, extract, opinions, reports, export

app = FastAPI(title="大模型辅助人物资料库系统", version="1.0.0")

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

@app.on_event("startup")
def startup():
    init_db()


@app.get("/api/health")
def healthcheck():
    return {
        "status": "ok",
        "database_url": "sqlite" if os.environ.get("DATABASE_URL", "sqlite:///./persons.db").startswith("sqlite") else "external"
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
        index = os.path.join(frontend_dist, "index.html")
        return FileResponse(index)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
