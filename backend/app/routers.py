from fastapi import APIRouter, HTTPException, UploadFile, status, Depends, Query
from fastapi.responses import StreamingResponse
from typing import List, Union
from datetime import datetime, timedelta
from .models import (
    FileMetadata, FileResponse, FileUpdate, DownloadResponse, MessageResponse, 
    FileBulkOperation, FolderCreate, FolderMetadata, FolderResponse, FileSearchParams,
    User
)
from .database import (
    mongodb, create_file_metadata, get_file_by_id, update_file_metadata, 
    delete_file_metadata, bulk_delete_files, get_files_in_path, search_files,
    advanced_search_files, create_folder, get_folder_by_path, get_folders_in_path,
    delete_folder, get_folder_by_id, update_folder
)
from .storage import minio_client
from .dependencies import validate_object_id
from .config import get_settings
from .auth import get_current_active_user
import uuid
import os
import io

router = APIRouter(prefix="/api")
settings = get_settings()

@router.post("/files/upload", response_model=FileResponse, status_code=status.HTTP_201_CREATED)
async def upload_file(
    file: UploadFile, 
    path: str = Query("/", description="Path to upload file to"),
    current_user: User = Depends(get_current_active_user)
):
    """Upload a file to MinIO and store metadata in MongoDB"""
    try:
        # Validate path exists if not root
        if path != "/":
            async with mongodb.collection("folders") as folders_collection:
                folder_exists = await get_folder_by_path(folders_collection, path)
                if not folder_exists:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail=f"Upload path '{path}' does not exist"
                    )
        
        # Generate unique object name using UUID and timestamp
        unique_id = str(uuid.uuid4())
        timestamp = datetime.now().timestamp()
        object_name = f"{current_user.username}_{timestamp}_{unique_id}_{file.filename}"
        
        # Read file content
        file_data = await file.read()
        file_size = len(file_data)
        
        # Upload to MinIO
        upload_success = minio_client.upload_file(
            object_name=object_name,
            data=file_data,
            content_type=file.content_type or "application/octet-stream",
            metadata={
                "original_filename": file.filename,
                "upload_timestamp": str(timestamp),
                "upload_path": path,
                "user_id": current_user.id
            }
        )
        
        if not upload_success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to upload file to storage"
            )
        
        # Create metadata document
        metadata = FileMetadata(
            filename=file.filename,
            size=file_size,
            content_type=file.content_type or "application/octet-stream",
            object_name=object_name,
            path=path,
            user_id=current_user.id  # Associate file with user
        )
        
        # Store metadata in MongoDB
        async with mongodb.collection("files") as collection:
            file_id = await create_file_metadata(collection, metadata.model_dump(exclude={"id"}))
        
        return FileResponse(
            id=file_id,
            filename=file.filename,
            size=file_size,
            content_type=file.content_type or "application/octet-stream",
            upload_date=metadata.upload_date,
            path=metadata.path
        )
        
    except HTTPException:
        raise
    except Exception as e:
        # Clean up MinIO object if MongoDB insert fails
        if 'object_name' in locals():
            minio_client.delete_file(object_name)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Upload failed: {str(e)}"
        )

@router.get("/files", response_model=List[FileResponse])
async def list_files(
    path: str = Query("/", description="Path to list files from"),
    skip: int = Query(0, ge=0, description="Number of files to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of files to return"),
    search: str = Query(None, description="Search query for filename"),
    current_user: User = Depends(get_current_active_user)
):
    """List files with optional filtering and pagination for current user"""
    try:
        async with mongodb.collection("files") as collection:
            if search:
                # Use text search if search query provided (only user's files)
                docs = await search_files(collection, search, path, skip, limit, user_id=current_user.id)
            else:
                # List files in path (only user's files)
                docs = await get_files_in_path(collection, path, skip, limit, user_id=current_user.id)
            
            files = []
            for doc in docs:
                files.append(
                    FileResponse(
                        id=str(doc["_id"]),
                        filename=doc["filename"],
                        size=doc["size"],
                        content_type=doc["content_type"],
                        upload_date=doc["upload_date"],
                        path=doc.get("path", "/")
                    )
                )
            return files
            
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list files: {str(e)}"
        )

@router.get("/files/{file_id}/download")
async def download_file(file_id: str, current_user: User = Depends(get_current_active_user)):
    """Stream file content directly from MinIO"""
    try:
        # Validate and convert file_id
        object_id = validate_object_id(file_id)
        
        # Get file metadata from MongoDB
        async with mongodb.collection("files") as collection:
            file_doc = await get_file_by_id(collection, file_id)
            
        if not file_doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="File not found"
            )
        
        # Get file content from MinIO
        file_data = minio_client.download_file(object_name=file_doc["object_name"])
        
        if not file_data:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to retrieve file from storage"
            )
        
        # Create streaming response
        def iterfile():
            yield file_data
        
        # Set appropriate headers
        headers = {
            'Content-Disposition': f'attachment; filename="{file_doc["filename"]}"',
            'Content-Type': file_doc.get("content_type", "application/octet-stream")
        }
        
        return StreamingResponse(
            iterfile(), 
            media_type=file_doc.get("content_type", "application/octet-stream"),
            headers=headers
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Download failed: {str(e)}"
        )

@router.put("/files/{file_id}/move", response_model=MessageResponse)
async def move_file(
    file_id: str, 
    target_data: dict,
    current_user: User = Depends(get_current_active_user)
):
    """Move a file to a different folder"""
    try:
        # Validate and convert file_id
        object_id = validate_object_id(file_id)
        
        # Get target path from request
        target_path = target_data.get("target_path", "/")
        
        # Get file metadata from MongoDB
        async with mongodb.collection("files") as collection:
            file_doc = await get_file_by_id(collection, file_id)
            
        if not file_doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="File not found"
            )
        
        # Check if target folder exists (if not root)
        if target_path != "/":
            async with mongodb.collection("folders") as folders_collection:
                target_folder = await get_folder_by_path(folders_collection, target_path)
                if not target_folder:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail=f"Target folder '{target_path}' does not exist"
                    )
        
        # Update file path in MongoDB
        update_data = {"path": target_path}
        async with mongodb.collection("files") as collection:
            result = await update_file_metadata(collection, file_id, update_data)
            
        if not result:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update file location"
            )
        
        return MessageResponse(message=f"File moved to {target_path} successfully")
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Move operation failed: {str(e)}"
        )

@router.put("/files/{file_id}", response_model=MessageResponse)
async def update_file(file_id: str, update_data: FileUpdate):
    """Update file metadata (rename, move to different path, etc.)"""
    try:
        # Validate and convert file_id
        object_id = validate_object_id(file_id)
        
        # Prepare update data
        update_dict = {}
        if update_data.filename is not None:
            update_dict["filename"] = update_data.filename
        if update_data.path is not None:
            update_dict["path"] = update_data.path
            
        if not update_dict:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No update data provided"
            )
        
        # Update filename in MongoDB
        async with mongodb.collection("files") as collection:
            success = await update_file_metadata(collection, file_id, update_dict)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="File not found"
            )
        
        return MessageResponse(message="File updated successfully")
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Update failed: {str(e)}"
        )

@router.delete("/files/{file_id}", response_model=MessageResponse)
async def delete_file(file_id: str, current_user: User = Depends(get_current_active_user)):
    """Delete a file from both MinIO storage and MongoDB (user can only delete their own files)"""
    try:
        # Validate and convert file_id
        object_id = validate_object_id(file_id)
        
        # Get file metadata from MongoDB
        async with mongodb.collection("files") as collection:
            file_doc = await get_file_by_id(collection, file_id)
            
        if not file_doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="File not found"
            )
        
        # Check if user owns the file or if file has no owner (legacy file)
        file_user_id = file_doc.get("user_id")
        
        # Allow deletion if:
        # 1. User owns the file, OR
        # 2. File has no user_id (legacy file from before authentication was working)
        if file_user_id is not None and file_user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have permission to delete this file"
            )
        
        # Delete from MinIO
        delete_success = minio_client.delete_file(file_doc["object_name"])
        if not delete_success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to delete file from storage"
            )
        
        # Delete metadata from MongoDB
        async with mongodb.collection("files") as collection:
            await delete_file_metadata(collection, file_id)
        
        return MessageResponse(message="File deleted successfully")
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Delete failed: {str(e)}"
        )

@router.put("/files/{file_id}/rename", response_model=MessageResponse)
async def rename_file(
    file_id: str, 
    rename_data: dict,
    current_user: User = Depends(get_current_active_user)
):
    """Rename a file (user can only rename their own files)"""
    try:
        # Validate and convert file_id
        object_id = validate_object_id(file_id)
        
        # Get new name from request
        new_name = rename_data.get("new_name")
        if not new_name or not new_name.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="New filename is required"
            )
        
        # Get file metadata from MongoDB
        async with mongodb.collection("files") as collection:
            file_doc = await get_file_by_id(collection, file_id)
            
        if not file_doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="File not found"
            )
        
        # Check if user owns the file or if file has no owner (legacy file)
        file_user_id = file_doc.get("user_id")
        
        # Allow rename if:
        # 1. User owns the file, OR
        # 2. File has no user_id (legacy file from before authentication was working)
        if file_user_id is not None and file_user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have permission to rename this file"
            )
        
        # Update filename in MongoDB
        async with mongodb.collection("files") as collection:
            update_data = {"filename": new_name.strip()}
            await update_file_metadata(collection, file_id, update_data)
        
        return MessageResponse(message="File renamed successfully")
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Rename failed: {str(e)}"
        )

@router.post("/files/bulk", response_model=MessageResponse)
async def bulk_file_operation(operation: FileBulkOperation):
    """Perform bulk operations on multiple files"""
    try:
        if operation.operation == "delete":
            # Get file metadata for all files
            async with mongodb.collection("files") as collection:
                object_names = []
                for file_id in operation.file_ids:
                    file_doc = await get_file_by_id(collection, file_id)
                    if file_doc:
                        object_names.append(file_doc["object_name"])
                
                # Delete from MinIO
                deleted_objects = minio_client.delete_files(object_names)
                
                # Delete metadata from MongoDB
                deleted_count = await bulk_delete_files(collection, operation.file_ids)
                
            return MessageResponse(
                message=f"Successfully deleted {deleted_count} files"
            )
            
        elif operation.operation == "move":
            # Move files to new path
            async with mongodb.collection("files") as collection:
                from .database import bulk_move_files
                moved_count = await bulk_move_files(
                    collection, 
                    operation.file_ids, 
                    operation.target_path
                )
                
            return MessageResponse(
                message=f"Successfully moved {moved_count} files to {operation.target_path}"
            )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Bulk operation failed: {str(e)}"
        )

@router.get("/storage/stats")
async def get_storage_stats(current_user: User = Depends(get_current_active_user)):
    """Get storage statistics for current user"""
    try:
        # Get user-specific statistics from MongoDB
        async with mongodb.collection("files") as collection:
            pipeline = [
                {"$match": {"user_id": current_user.id}},
                {"$group": {
                    "_id": None,
                    "total_files": {"$sum": 1},
                    "total_size": {"$sum": "$size"}
                }}
            ]
            result = await collection.aggregate(pipeline).to_list(1)
            
        if result:
            stats = {
                "total_files": result[0]["total_files"],
                "total_size": result[0]["total_size"],
                "total_size_mb": round(result[0]["total_size"] / (1024 * 1024), 2),
                "file_count": result[0]["total_files"],
                "user": current_user.username
            }
        else:
            stats = {
                "total_files": 0,
                "total_size": 0,
                "total_size_mb": 0.0,
                "file_count": 0,
                "user": current_user.username
            }
            
        return stats
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get storage stats: {str(e)}"
        )

# Advanced Features

@router.post("/folders", response_model=FolderResponse, status_code=status.HTTP_201_CREATED)
async def create_folder_endpoint(folder_data: FolderCreate):
    """Create a new folder"""
    try:
        # Build full path
        full_path = os.path.join(folder_data.path, folder_data.name).replace("\\", "/")
        if not full_path.startswith("/"):
            full_path = "/" + full_path
        
        # Check if folder already exists
        async with mongodb.collection("folders") as collection:
            existing = await get_folder_by_path(collection, full_path)
            if existing:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Folder already exists"
                )
            
            # Create folder metadata
            folder_metadata = FolderMetadata(
                name=folder_data.name,
                path=folder_data.path,
                full_path=full_path
            )
            
            folder_id = await create_folder(collection, folder_metadata.model_dump(exclude={"id"}))
            
            return FolderResponse(
                id=folder_id,
                name=folder_data.name,
                path=folder_data.path,
                full_path=full_path,
                created_date=folder_metadata.created_date,
                is_folder=True
            )
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create folder: {str(e)}"
        )

@router.get("/folders", response_model=List[FolderResponse])
async def list_folders(path: str = Query("/", description="Path to list folders from")):
    """List folders in a specific path"""
    try:
        async with mongodb.collection("folders") as collection:
            folders_data = await get_folders_in_path(collection, path)
            
            folders = []
            for folder in folders_data:
                folders.append(FolderResponse(
                    id=str(folder["_id"]),
                    name=folder["name"],
                    path=folder["path"],
                    full_path=folder["full_path"],
                    created_date=folder["created_date"],
                    is_folder=True
                ))
            
            return folders
            
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list folders: {str(e)}"
        )

@router.delete("/folders/{folder_id}", response_model=MessageResponse)
async def delete_folder_endpoint(folder_id: str):
    """Delete a folder (only if empty)"""
    try:
        # Validate folder exists
        async with mongodb.collection("folders") as folders_collection:
            folder = await get_folder_by_id(folders_collection, folder_id)
            if not folder:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Folder not found"
                )
            
            # Check if folder contains files
            async with mongodb.collection("files") as files_collection:
                files_in_folder = await get_files_in_path(files_collection, folder["full_path"], 0, 1)
                if files_in_folder:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Cannot delete folder: contains files"
                    )
            
            # Check if folder contains subfolders
            subfolders = await get_folders_in_path(folders_collection, folder["full_path"])
            if subfolders:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Cannot delete folder: contains subfolders"
                )
            
            # Delete folder
            success = await delete_folder(folders_collection, folder_id)
            if not success:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Folder not found"
                )
            
            return MessageResponse(message="Folder deleted successfully")
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete folder: {str(e)}"
        )

@router.put("/folders/{folder_id}", response_model=MessageResponse)
async def update_folder_endpoint(folder_id: str, update_data: dict):
    """Update a folder's name"""
    try:
        new_name = update_data.get("name")
        if not new_name or not new_name.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Folder name is required"
            )
        
        new_name = new_name.strip()
        
        # Validate folder exists
        async with mongodb.collection("folders") as folders_collection:
            folder = await get_folder_by_id(folders_collection, folder_id)
            if not folder:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Folder not found"
                )
            
            # Build new path
            parent_path = '/'.join(folder["full_path"].split('/')[:-1]) if '/' in folder["full_path"] else ""
            new_full_path = f"{parent_path}/{new_name}" if parent_path else new_name
            
            # Check if a folder with the new name already exists in the same parent
            existing = await get_folder_by_path(folders_collection, new_full_path)
            if existing and existing.get("_id") != folder.get("_id"):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="A folder with this name already exists in the same location"
                )
            
            # Update folder
            update_fields = {
                "name": new_name,
                "full_path": new_full_path,
                "modified_date": datetime.utcnow()
            }
            
            success = await update_folder(folders_collection, folder_id, update_fields)
            if not success:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Failed to update folder"
                )
            
            return MessageResponse(message="Folder renamed successfully")
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update folder: {str(e)}"
        )

@router.get("/browse", response_model=dict)
async def browse_path(path: str = Query("/", description="Path to browse"), current_user: User = Depends(get_current_active_user)):
    """Browse files and folders in a path (combined view)"""
    try:
        # Get folders
        async with mongodb.collection("folders") as folders_collection:
            folders_data = await get_folders_in_path(folders_collection, path)
            
        # Get files
        async with mongodb.collection("files") as files_collection:
            files_data = await get_files_in_path(files_collection, path)
        
        # Format folders
        folders = []
        for folder in folders_data:
            folders.append({
                "id": str(folder["_id"]),
                "name": folder["name"],
                "type": "folder",
                "path": folder["path"],
                "full_path": folder["full_path"],
                "created_date": folder["created_date"],
                "is_folder": True
            })
        
        # Format files
        files = []
        for file in files_data:
            files.append({
                "id": str(file["_id"]),
                "name": file["filename"],
                "type": "file",
                "size": file["size"],
                "content_type": file["content_type"],
                "upload_date": file["upload_date"],
                "path": file["path"],
                "is_folder": False
            })
        
        return {
            "path": path,
            "folders": folders,
            "files": files,
            "total_folders": len(folders),
            "total_files": len(files)
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to browse path: {str(e)}"
        )

@router.post("/files/search", response_model=List[FileResponse])
async def advanced_file_search(search_params: FileSearchParams, current_user: User = Depends(get_current_active_user)):
    """Advanced file search with filtering and sorting for current user"""
    try:
        async with mongodb.collection("files") as collection:
            # Add user_id to search parameters
            search_params_dict = search_params.model_dump()
            search_params_dict["user_id"] = current_user.id
            
            files_data = await advanced_search_files(
                collection, 
                search_params_dict
            )
            
            files = []
            for file in files_data:
                files.append(FileResponse(
                    id=str(file["_id"]),
                    filename=file["filename"],
                    size=file["size"],
                    content_type=file["content_type"],
                    upload_date=file["upload_date"],
                    path=file["path"]
                ))
            
            return files
            
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Advanced search failed: {str(e)}"
        )

@router.get("/files/{file_id}/preview")
async def get_file_preview(file_id: str, current_user: User = Depends(get_current_active_user)):
    """Get file preview URL for supported file types"""
    try:
        # Validate and get file metadata
        async with mongodb.collection("files") as collection:
            file_doc = await get_file_by_id(collection, file_id)
            
        if not file_doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="File not found"
            )
        
        content_type = file_doc["content_type"]
        
        # Check if file type supports preview
        previewable_types = [
            "image/", "text/", "application/pdf", 
            "application/json", "application/xml"
        ]
        
        is_previewable = any(content_type.startswith(pt) for pt in previewable_types)
        
        if not is_previewable:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File type not supported for preview"
            )
        
        # Generate preview URL using our own API endpoint
        preview_url = f"/api/files/{file_id}/stream"
        
        return {
            "preview_url": preview_url,
            "content_type": content_type,
            "name": file_doc["filename"],
            "size": file_doc["size"],
            "is_previewable": True
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Preview generation failed: {str(e)}"
        )

@router.get("/files/{file_id}/stream")
async def stream_file(file_id: str):
    """Stream file content directly for preview"""
    try:
        # Validate and convert file_id
        object_id = validate_object_id(file_id)
        
        # Get file metadata from MongoDB
        async with mongodb.collection("files") as collection:
            file_doc = await get_file_by_id(collection, file_id)
            
        if not file_doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="File not found"
            )
        
        # Get file content from MinIO
        file_data = minio_client.download_file(object_name=file_doc["object_name"])
        
        if not file_data:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to retrieve file from storage"
            )
        
        # Create streaming response for preview (inline display)
        def iterfile():
            yield file_data
        
        # Set appropriate headers for inline display
        headers = {
            'Content-Type': file_doc.get("content_type", "application/octet-stream"),
            'Cache-Control': 'public, max-age=3600'  # Cache for 1 hour
        }
        
        return StreamingResponse(
            iterfile(), 
            media_type=file_doc.get("content_type", "application/octet-stream"),
            headers=headers
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"File streaming failed: {str(e)}"
        )
