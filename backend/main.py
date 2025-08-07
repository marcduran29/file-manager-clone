from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import router
from app.auth_routes import router as auth_router
from app.config import get_settings
from app.lifecycle import lifespan

settings = get_settings()

app = FastAPI(
    title="File Management API",
    description="API for managing file uploads with MinIO storage and MongoDB metadata",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth_router)
app.include_router(router)

# Root endpoint with helpful message
@app.get("/")
async def root():
    return {
        "message": "File Management API",
        "frontend_url": "http://localhost:3000"
    }

# Health check endpoint
@app.get("/health")
async def health_check():
    return {"status": "healthy"}

# Favicon endpoint to prevent 404 errors
@app.get("/favicon.ico")
async def favicon():
    return {"message": "No favicon available - this is an API server"}
