from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.config import settings
from app.api.routes_health import router as health_router
from app.api.routes_graph import router as graph_router
from app.api.routes_algorithms import router as algorithms_router
from app.api.routes_scenarios import router as scenarios_router
from app.api.routes_experiments import router as experiments_router
from app.network.graph_service import graph_service

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup actions
    print(f"Starting {settings.PROJECT_NAME} v{settings.VERSION}")
    print(f"Default study area: {settings.DEFAULT_AREA}")
    yield
    # Shutdown actions
    print("Shutting down backend services...")

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Comparative AI Search Algorithm Visualization Platform on Dhaka Road Network",
    lifespan=lifespan
)

# CORS setup for frontend-backend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(health_router, prefix=settings.API_V1_STR)
app.include_router(graph_router, prefix=settings.API_V1_STR)
app.include_router(algorithms_router, prefix=settings.API_V1_STR)
app.include_router(scenarios_router, prefix=settings.API_V1_STR)
app.include_router(experiments_router, prefix=settings.API_V1_STR)

from fastapi.staticfiles import StaticFiles
from pathlib import Path

def root():
    return {
        "message": f"Welcome to {settings.PROJECT_NAME}",
        "docs_url": "/docs",
        "health_check": f"{settings.API_V1_STR}/health",
        "graph_metadata": f"{settings.API_V1_STR}/graph/metadata"
    }

# Mount frontend production build if available
frontend_dist = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if frontend_dist.exists():
    app.mount("/", StaticFiles(directory=str(frontend_dist), html=True), name="frontend")
else:
    app.get("/")(root)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host=settings.HOST, port=settings.PORT, reload=True)
