from fastapi import HTTPException, status
from bson.objectid import ObjectId
from bson.errors import InvalidId

def validate_object_id(id: str) -> ObjectId:
    try:
        return ObjectId(id)
    except (InvalidId, TypeError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file ID format"
        )
