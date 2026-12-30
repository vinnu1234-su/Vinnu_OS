from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from services.platform_admin.routes.auth_routes import router as auth_router
from services.platform_admin.routes.health_routes import router as health_router
from services.platform_admin.routes.management_routes import router as management_router


def create_app() -> FastAPI:
    application = FastAPI(
        title="VinnuOS Platform Admin API",
        version="0.1.0",
        description="Identity and access service for VinnuOS platform administrators.",
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173"],
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH"],
        allow_headers=["*"],
    )
    application.include_router(health_router, prefix="/api")
    application.include_router(auth_router, prefix="/api/v1")
    application.include_router(management_router, prefix="/api/v1")
    return application


app = create_app()
