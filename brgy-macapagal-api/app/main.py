from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.routers import auth, document_requests, extensions

app = FastAPI(
    title=settings.app_name,
    description="REST API for Barangay Macapagal document requests, complaints, announcements, and directories.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["System"])
def root():
    return {
        "message": "Barangay Macapagal Management System REST API",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health", tags=["System"])
def health_check():
    return {"status": "ok"}


app.include_router(auth.router)
app.include_router(document_requests.router)
app.include_router(extensions.router)
