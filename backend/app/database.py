from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import IndexModel, ASCENDING, DESCENDING
from contextlib import asynccontextmanager
from typing import AsyncGenerator
import logging
from .config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)

class MongoDB:
    def __init__(self):
        self.client: AsyncIOMotorClient = None
        self.db: AsyncIOMotorDatabase = None

    async def connect(self):
        """Connect to MongoDB and initialize collections and indexes"""
        try:
            self.client = AsyncIOMotorClient(settings.mongo_uri)
            self.db = self.client.filemanager
            
            # Create indexes
            await self._create_indexes()
            
            logger.info("Connected to MongoDB")
        except Exception as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            raise

    async def close(self):
        """Close MongoDB connection"""
        if self.client:
            self.client.close()
            logger.info("Closed MongoDB connection")

    async def _create_indexes(self):
        """Create necessary indexes for the files collection"""
        # Collection for storing file metadata
        files_collection = self.db.files
        
        # Collection for storing folder metadata
        folders_collection = self.db.folders
        
        try:
            # Define indexes for files
            file_indexes = [
                IndexModel([("filename", ASCENDING)], name="filename_idx"),
                IndexModel([("upload_date", DESCENDING)], name="upload_date_idx"),
                IndexModel([("path", ASCENDING)], name="path_idx"),
                IndexModel([("size", DESCENDING)], name="size_idx"),
                IndexModel([("content_type", ASCENDING)], name="content_type_idx"),
                IndexModel([("user_id", ASCENDING)], name="user_id_idx"),
                IndexModel(
                    [("filename", "text"), ("path", "text")],
                    name="text_search_idx",
                    weights={"filename": 10, "path": 5}
                ),
                # Drop the old unique constraint and create a regular compound index
                IndexModel(
                    [("path", ASCENDING), ("filename", ASCENDING)],
                    name="path_filename_compound_idx"  # Different name to avoid conflict
                ),
                # Compound index for user-specific queries
                IndexModel(
                    [("user_id", ASCENDING), ("path", ASCENDING)],
                    name="user_path_compound_idx"
                )
            ]
            
            # Define indexes for folders
            folder_indexes = [
                IndexModel([("name", ASCENDING)], name="folder_name_idx"),
                IndexModel([("path", ASCENDING)], name="folder_path_idx"),
                IndexModel([("full_path", ASCENDING)], name="folder_full_path_idx", unique=True),
                IndexModel([("created_date", DESCENDING)], name="folder_created_date_idx")
            ]
            
            # Define indexes for users
            user_indexes = [
                IndexModel([("username", ASCENDING)], name="username_idx", unique=True),
                IndexModel([("created_date", DESCENDING)], name="user_created_date_idx")
            ]
            
            # Try to drop the problematic old index first
            try:
                await files_collection.drop_index("path_filename_idx")
                logger.info("Dropped old path_filename_idx index")
            except Exception as e:
                logger.info(f"Old index not found or already dropped: {e}")
            
            # Create indexes
            await files_collection.create_indexes(file_indexes)
            await folders_collection.create_indexes(folder_indexes)
            await self.db.users.create_indexes(user_indexes)
            logger.info("Created MongoDB indexes")
            
        except Exception as e:
            logger.error(f"Error creating indexes: {e}")
            # Don't fail startup if indexes can't be created
            logger.warning("Continuing without all indexes")
            pass

    @asynccontextmanager
    async def collection(self, name: str) -> AsyncGenerator:
        """Get a collection with automatic error handling"""
        try:
            collection = self.db[name]
            yield collection
        except Exception as e:
            logger.error(f"Error accessing collection {name}: {e}")
            raise

# Create global MongoDB instance
mongodb = MongoDB()

async def get_database():
    """Get the database instance for authentication"""
    return mongodb.db

async def get_collection(name: str = "files"):
    """Dependency for getting MongoDB collection"""
    async with mongodb.collection(name) as collection:
        yield collection

# Database queries
async def create_file_metadata(collection, metadata: dict) -> str:
    """Create file metadata document"""
    result = await collection.insert_one(metadata)
    return str(result.inserted_id)

async def get_file_by_id(collection, file_id: str) -> dict:
    """Get file metadata by ID"""
    from bson import ObjectId
    return await collection.find_one({"_id": ObjectId(file_id)})

async def get_files_in_path(collection, path: str, skip: int = 0, limit: int = 100, user_id: str = None) -> list:
    """Get files in a specific path for a specific user"""
    query = {"path": path}
    if user_id:
        query["user_id"] = user_id
    cursor = collection.find(query).skip(skip).limit(limit)
    return await cursor.to_list(length=limit)

async def update_file_metadata(collection, file_id: str, update_data: dict) -> bool:
    """Update file metadata"""
    from bson import ObjectId
    result = await collection.update_one(
        {"_id": ObjectId(file_id)},
        {"$set": update_data}
    )
    return result.modified_count > 0

async def delete_file_metadata(collection, file_id: str) -> bool:
    """Delete file metadata"""
    from bson import ObjectId
    result = await collection.delete_one({"_id": ObjectId(file_id)})
    return result.deleted_count > 0

async def bulk_delete_files(collection, file_ids: list[str]) -> int:
    """Delete multiple files"""
    from bson import ObjectId
    result = await collection.delete_many({
        "_id": {"$in": [ObjectId(id) for id in file_ids]}
    })
    return result.deleted_count

async def bulk_move_files(collection, file_ids: list[str], target_path: str) -> int:
    """Move multiple files to a new path"""
    from bson import ObjectId
    result = await collection.update_many(
        {"_id": {"$in": [ObjectId(id) for id in file_ids]}},
        {"$set": {"path": target_path}}
    )
    return result.modified_count

async def search_files(collection, query: str, path: str = "/", skip: int = 0, limit: int = 100, user_id: str = None) -> list:
    """Search files by text query in a specific path for a specific user"""
    search_query = {
        "$and": [
            {"$text": {"$search": query}},
            {"path": {"$regex": f"^{path}"}}
        ]
    }
    
    if user_id:
        search_query["$and"].append({"user_id": user_id})
    
    cursor = collection.find(
        search_query,
        {"score": {"$meta": "textScore"}}
    ).sort([("score", {"$meta": "textScore"})]).skip(skip).limit(limit)
    
    return await cursor.to_list(length=limit)

async def advanced_search_files(collection, params: dict) -> list:
    """Advanced file search with sorting and filtering"""
    from bson import ObjectId
    
    # Build query
    query = {}
    
    # User filter
    if params.get("user_id"):
        query["user_id"] = params["user_id"]
    
    # Path filter
    if params.get("path", "/") != "/":
        query["path"] = {"$regex": f"^{params['path']}"}
    
    # Text search
    if params.get("query"):
        query["$text"] = {"$search": params["query"]}
    
    # File type filter
    if params.get("file_type"):
        query["content_type"] = {"$regex": params["file_type"], "$options": "i"}
    
    # Build sort criteria
    sort_field = params.get("sort_by", "name")
    sort_order = 1 if params.get("sort_order", "asc") == "asc" else -1
    
    # Map sort field names
    sort_mapping = {
        "name": "filename",
        "date": "upload_date", 
        "size": "size"
    }
    
    sort_criteria = [(sort_mapping.get(sort_field, "filename"), sort_order)]
    
    # Add text score sorting if text search
    if params.get("query"):
        sort_criteria.insert(0, ("score", {"$meta": "textScore"}))
    
    # Execute query
    projection = {"score": {"$meta": "textScore"}} if params.get("query") else {}
    cursor = collection.find(query, projection).sort(sort_criteria)
    cursor = cursor.skip(params.get("skip", 0)).limit(params.get("limit", 100))
    
    return await cursor.to_list(length=params.get("limit", 100))

# Folder operations
async def create_folder(collection, folder_data: dict) -> str:
    """Create folder metadata document"""
    result = await collection.insert_one(folder_data)
    return str(result.inserted_id)

async def get_folder_by_path(collection, full_path: str) -> dict:
    """Get folder metadata by full path"""
    return await collection.find_one({"full_path": full_path})

async def get_folders_in_path(collection, path: str) -> list:
    """Get folders in a specific path"""
    cursor = collection.find({"path": path})
    return await cursor.to_list(length=None)

async def delete_folder(collection, folder_id: str) -> bool:
    """Delete folder metadata"""
    from bson import ObjectId
    result = await collection.delete_one({"_id": ObjectId(folder_id)})
    return result.deleted_count > 0

async def get_folder_by_id(collection, folder_id: str) -> dict:
    """Get folder metadata by ID"""
    from bson import ObjectId
    return await collection.find_one({"_id": ObjectId(folder_id)})

async def update_folder(collection, folder_id: str, update_data: dict) -> bool:
    """Update folder metadata"""
    from bson import ObjectId
    result = await collection.update_one(
        {"_id": ObjectId(folder_id)},
        {"$set": update_data}
    )
    return result.modified_count > 0
