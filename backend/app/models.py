from datetime import datetime
from typing import Optional
from bson import ObjectId
from pydantic import BaseModel, Field, HttpUrl, field_validator, ConfigDict
import re

class MongoBaseModel(BaseModel):
    """Base model with MongoDB ObjectId configuration"""
    model_config = ConfigDict(
        json_encoders = {ObjectId: str},
        populate_by_name = True,
        arbitrary_types_allowed = True
    )
    
    id: Optional[str] = Field(alias="_id", default=None)

class FileMetadata(MongoBaseModel):
    """Model for storing file metadata in MongoDB"""
    filename: str = Field(..., min_length=1, max_length=255)
    size: int = Field(..., gt=0)
    content_type: str
    upload_date: datetime = Field(default_factory=datetime.now)
    object_name: str  # The unique name in MinIO storage
    path: str = Field(default="/")  # For folder structure support
    user_id: str  # Owner of the file
    
    @field_validator('filename')
    @classmethod
    def validate_filename(cls, v):
        # Check for invalid characters in filename
        if re.search(r'[<>:"/\\|?*]', v):
            raise ValueError("Filename contains invalid characters")
        return v

    @field_validator('content_type')
    @classmethod
    def validate_content_type(cls, v):
        if not v or len(v.strip()) == 0:
            return "application/octet-stream"
        return v

class FileCreate(BaseModel):
    """Model for file creation request"""
    filename: str
    content_type: str
    size: int

class FileUpdate(BaseModel):
    """Model for file update request"""
    filename: Optional[str] = None
    path: Optional[str] = None

class FileResponse(MongoBaseModel):
    """Model for file response"""
    filename: str
    size: int
    content_type: str
    upload_date: datetime
    path: str
    download_url: Optional[HttpUrl] = None

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "_id": "507f1f77bcf86cd799439011",
                "filename": "example.pdf",
                "size": 1024,
                "content_type": "application/pdf",
                "upload_date": "2025-08-06T10:00:00",
                "path": "/documents",
                "download_url": "http://localhost:9000/files/example.pdf"
            }
        }
    )

class FileBulkOperation(BaseModel):
    """Model for bulk file operations"""
    file_ids: list[str] = Field(..., min_items=1)
    operation: str = Field(..., pattern="^(delete|move)$")
    target_path: Optional[str] = None  # For move operations

    @field_validator('target_path')
    @classmethod
    def validate_target_path(cls, v, info):
        if info.data.get('operation') == 'move' and not v:
            raise ValueError("target_path is required for move operations")
        if v and not v.startswith('/'):
            raise ValueError("target_path must start with /")
        return v

class DownloadResponse(BaseModel):
    download_url: HttpUrl

class MessageResponse(BaseModel):
    message: str

class FolderCreate(BaseModel):
    """Model for folder creation request"""
    name: str = Field(..., min_length=1, max_length=255)
    path: str = Field(default="/")
    
    @field_validator('name')
    @classmethod
    def validate_folder_name(cls, v):
        # Check for invalid characters in folder name
        if re.search(r'[<>:"/\\|?*]', v):
            raise ValueError("Folder name contains invalid characters")
        return v

class FolderMetadata(MongoBaseModel):
    """Model for storing folder metadata in MongoDB"""
    name: str = Field(..., min_length=1, max_length=255)
    path: str = Field(default="/")  # Parent path
    full_path: str  # Complete path including this folder
    created_date: datetime = Field(default_factory=datetime.now)
    is_folder: bool = Field(default=True)
    
    @field_validator('name')
    @classmethod
    def validate_folder_name(cls, v):
        if re.search(r'[<>:"/\\|?*]', v):
            raise ValueError("Folder name contains invalid characters")
        return v

class FolderResponse(MongoBaseModel):
    """Model for folder response"""
    name: str
    path: str
    full_path: str
    created_date: datetime
    is_folder: bool = True

class FileSearchParams(BaseModel):
    """Model for advanced file search parameters"""
    query: Optional[str] = None
    path: str = Field(default="/")
    file_type: Optional[str] = None  # Filter by content_type
    sort_by: str = Field(default="name", pattern="^(name|date|size)$")
    sort_order: str = Field(default="asc", pattern="^(asc|desc)$")
    skip: int = Field(default=0, ge=0)
    limit: int = Field(default=100, ge=1, le=1000)

# User authentication models
class UserCreate(BaseModel):
    """Model for user registration"""
    username: str = Field(..., min_length=3, max_length=50)
    email: str = Field(..., min_length=5, max_length=100)
    password: str = Field(..., min_length=6, max_length=100)
    
    @field_validator('username')
    @classmethod
    def validate_username(cls, v):
        # Only allow alphanumeric characters and underscores
        if not re.match(r'^[a-zA-Z0-9_]+$', v):
            raise ValueError("Username can only contain letters, numbers, and underscores")
        return v.lower()
    
    @field_validator('email')
    @classmethod
    def validate_email(cls, v):
        # Basic email validation
        if not re.match(r'^[^@]+@[^@]+\.[^@]+$', v):
            raise ValueError("Invalid email format")
        return v.lower()

class UserLogin(BaseModel):
    """Model for user login"""
    username: str
    password: str

class User(MongoBaseModel):
    """Model for user in database"""
    username: str = Field(..., unique=True)
    email: str = Field(..., unique=True)
    hashed_password: str
    created_date: datetime = Field(default_factory=datetime.now)
    is_active: bool = Field(default=True)

class UserResponse(BaseModel):
    """Model for user response (without password)"""
    username: str
    email: str
    created_date: datetime
    is_active: bool

class Token(BaseModel):
    """Model for JWT token response"""
    access_token: str
    token_type: str = "bearer"

class TokenData(BaseModel):
    """Model for token data"""
    username: Optional[str] = None
