from fastapi import FastAPI
from contextlib import asynccontextmanager
from app.database import mongodb
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle management for the FastAPI application"""
    # Startup: Connect to MongoDB
    await mongodb.connect()
    
    yield
    
    # Shutdown: Close MongoDB connection
    await mongodb.close()
