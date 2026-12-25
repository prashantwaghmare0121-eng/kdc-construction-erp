import os
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.core.config import settings
from app.database.connection import get_db
from app.routers import (
    auth,
    projects,
    sites,
    materials,
    material_requests,
    procurement,
    inventory,
    operations,
    reports,
)

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Centralized Construction Operations & Management API for Konark Darshan Constructions Pvt. Ltd."
)

raw_origins = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
allowed_origins = [origin.strip() for origin in raw_origins.split(",") if origin.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(sites.router)
app.include_router(materials.router)
app.include_router(material_requests.router)
app.include_router(procurement.router)
app.include_router(inventory.router)
app.include_router(operations.router)
app.include_router(reports.router)

@app.get("/", tags=["Root"])
def read_root():
    return {"message": "Welcome to KDC Construction Management API", "docs": "/docs"}

@app.get("/health", tags=["Health"])
def health_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {
        "status": "healthy",
        "database": "connected",
        "environment": settings.APP_ENV
    }
