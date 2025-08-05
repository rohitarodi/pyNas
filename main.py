from fastapi import FastAPI, File, UploadFile, HTTPException, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.security import HTTPBearer
from sqlalchemy.orm import Session
from pydantic import BaseModel
import os
import shutil
from pathlib import Path
from typing import List, Optional
import uuid
from datetime import datetime, timedelta
import zipfile
import io

from models import create_tables, get_db, Photo
from photo_service import PhotoService
# Authentication removed for ultra-lite version

app = FastAPI(title="PyNAS Photo Server", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

photo_service = PhotoService()

# Create database tables on startup
create_tables()

@app.get("/api/")
async def api_root():
    return {"message": "PyNAS Photo Server API", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

@app.post("/api/upload")
async def upload_photos(files: List[UploadFile] = File(...), db: Session = Depends(get_db)):
    uploaded_photos = []
    
    for file in files:
        # Validate file type
        if not file.content_type or not file.content_type.startswith('image/'):
            raise HTTPException(status_code=400, detail=f"File {file.filename} is not an image")
        
        try:
            # Read file content
            content = await file.read()
            
            # Save photo
            filename, file_path = photo_service.save_photo(content, file.filename)
            
            # Extract metadata
            exif_data = photo_service.extract_exif_data(file_path)
            
            # Skip face detection for lite version
            faces_count, face_data = 0, "[]"
            
            # Create thumbnail
            photo_service.create_thumbnail(file_path, filename)
            
            # Save to database
            photo = Photo(
                filename=filename,
                original_filename=file.filename,
                file_path=file_path,
                file_size=len(content),
                mime_type=file.content_type,
                taken_date=exif_data.get('taken_date'),
                camera_make=exif_data.get('camera_make'),
                camera_model=exif_data.get('camera_model'),
                latitude=exif_data.get('latitude'),
                longitude=exif_data.get('longitude'),
                width=exif_data.get('width'),
                height=exif_data.get('height'),
                faces_detected=0,
                face_data="[]"
            )
            
            db.add(photo)
            db.commit()
            db.refresh(photo)
            
            uploaded_photos.append({
                "id": photo.id,
                "filename": photo.filename,
                "original_filename": photo.original_filename,
                "upload_date": photo.upload_date,
                "taken_date": photo.taken_date,
                "faces_detected": photo.faces_detected,
                "file_size": photo.file_size
            })
            
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Error processing {file.filename}: {str(e)}")
    
    return {"message": f"Successfully uploaded {len(uploaded_photos)} photos", "photos": uploaded_photos}

@app.get("/api/photos")
async def get_photos(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db)
):
    photos = db.query(Photo).offset(skip).limit(limit).all()
    
    photo_list = []
    for photo in photos:
        photo_list.append({
            "id": photo.id,
            "filename": photo.filename,
            "original_filename": photo.original_filename,
            "upload_date": photo.upload_date,
            "taken_date": photo.taken_date,
            "camera_make": photo.camera_make,
            "camera_model": photo.camera_model,
            "latitude": photo.latitude,
            "longitude": photo.longitude,
            "width": photo.width,
            "height": photo.height,
            "faces_detected": photo.faces_detected,
            "file_size": photo.file_size,
            "thumbnail_url": f"/uploads/thumbnails/{photo.filename}",
            "image_url": f"/uploads/photos/{photo.filename}"
        })
    
    return {"photos": photo_list, "total": len(photo_list)}

@app.get("/api/photo/{photo_id}")
async def get_photo(photo_id: int, db: Session = Depends(get_db)):
    photo = db.query(Photo).filter(Photo.id == photo_id).first()
    if not photo:
        raise HTTPException(status_code=404, detail="Photo not found")
    
    return {
        "id": photo.id,
        "filename": photo.filename,
        "original_filename": photo.original_filename,
        "upload_date": photo.upload_date,
        "taken_date": photo.taken_date,
        "camera_make": photo.camera_make,
        "camera_model": photo.camera_model,
        "latitude": photo.latitude,
        "longitude": photo.longitude,
        "width": photo.width,
        "height": photo.height,
        "faces_detected": photo.faces_detected,
        "face_data": photo.face_data,
        "file_size": photo.file_size,
        "thumbnail_url": f"/uploads/thumbnails/{photo.filename}",
        "image_url": f"/uploads/photos/{photo.filename}"
    }

@app.delete("/api/photo/{photo_id}")
async def delete_photo(photo_id: int, db: Session = Depends(get_db)):
    photo = db.query(Photo).filter(Photo.id == photo_id).first()
    if not photo:
        raise HTTPException(status_code=404, detail="Photo not found")
    
    # Delete files
    deleted_files = []
    try:
        # Delete main photo file
        photo_path = Path(photo.file_path)
        print(f"Attempting to delete photo: {photo_path}")
        if photo_path.exists():
            photo_path.unlink()
            deleted_files.append(f"photo: {photo_path}")
        else:
            print(f"Photo file not found: {photo_path}")
        
        # Delete thumbnail - construct path properly
        thumbnail_path = UPLOAD_DIR / "thumbnails" / photo.filename
        print(f"Attempting to delete thumbnail: {thumbnail_path}")
        if thumbnail_path.exists():
            thumbnail_path.unlink()
            deleted_files.append(f"thumbnail: {thumbnail_path}")
        else:
            print(f"Thumbnail file not found: {thumbnail_path}")
            
    except Exception as e:
        print(f"Error deleting files: {e}")
        raise HTTPException(status_code=500, detail=f"Error deleting files: {str(e)}")
    
    # Delete from database
    db.delete(photo)
    db.commit()
    
    return {"message": "Photo deleted successfully", "deleted_files": deleted_files}

class BulkDeleteRequest(BaseModel):
    photo_ids: List[int]

@app.post("/api/photos/bulk-delete")
async def bulk_delete_photos(request: BulkDeleteRequest, db: Session = Depends(get_db)):
    photos = db.query(Photo).filter(Photo.id.in_(request.photo_ids)).all()
    
    deleted_count = 0
    deleted_files = []
    
    for photo in photos:
        try:
            # Delete main photo file
            photo_path = Path(photo.file_path)
            print(f"Bulk delete - attempting to delete photo: {photo_path}")
            if photo_path.exists():
                photo_path.unlink()
                deleted_files.append(f"photo: {photo_path}")
            
            # Delete thumbnail
            thumbnail_path = UPLOAD_DIR / "thumbnails" / photo.filename
            print(f"Bulk delete - attempting to delete thumbnail: {thumbnail_path}")
            if thumbnail_path.exists():
                thumbnail_path.unlink()
                deleted_files.append(f"thumbnail: {thumbnail_path}")
            
            # Delete from database
            db.delete(photo)
            deleted_count += 1
        except Exception as e:
            print(f"Error deleting photo {photo.id}: {e}")
    
    db.commit()
    return {"message": f"Successfully deleted {deleted_count} photos", "deleted_files": deleted_files}

class BulkDownloadRequest(BaseModel):
    photo_ids: List[int]

@app.post("/api/photos/bulk-download")
async def bulk_download_photos(request: BulkDownloadRequest, db: Session = Depends(get_db)):
    photos = db.query(Photo).filter(Photo.id.in_(request.photo_ids)).all()
    
    if not photos:
        raise HTTPException(status_code=404, detail="No photos found")
    
    # Create zip file in memory
    zip_buffer = io.BytesIO()
    
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        for photo in photos:
            photo_path = Path(photo.file_path)
            if photo_path.exists():
                # Use original filename for download
                zip_file.write(photo_path, photo.original_filename)
    
    zip_buffer.seek(0)
    
    # Return as streaming response
    return StreamingResponse(
        io.BytesIO(zip_buffer.read()),
        media_type="application/zip",
        headers={"Content-Disposition": f"attachment; filename=photos_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"}
    )

@app.get("/api/storage")
async def get_storage_info():
    try:
        # Get disk usage for uploads directory
        upload_path = UPLOAD_DIR
        stat = shutil.disk_usage(upload_path)
        
        total_bytes = stat.total
        used_bytes = stat.total - stat.free
        free_bytes = stat.free
        
        # Convert to human readable format
        def bytes_to_human(bytes_val):
            for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
                if bytes_val < 1024.0:
                    return f"{bytes_val:.1f} {unit}"
                bytes_val /= 1024.0
            return f"{bytes_val:.1f} PB"
        
        # Calculate photos directory size
        photos_size = 0
        photos_dir = UPLOAD_DIR / "photos"
        if photos_dir.exists():
            for file_path in photos_dir.rglob('*'):
                if file_path.is_file():
                    photos_size += file_path.stat().st_size
        
        return {
            "total": bytes_to_human(total_bytes),
            "used": bytes_to_human(used_bytes),
            "free": bytes_to_human(free_bytes),
            "photos_size": bytes_to_human(photos_size),
            "usage_percent": round((used_bytes / total_bytes) * 100, 1),
            "total_bytes": total_bytes,
            "free_bytes": free_bytes,
            "used_bytes": used_bytes
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting storage info: {str(e)}")

# Mount static files AFTER all API routes
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# Serve frontend static files
if os.path.exists("frontend/dist"):
    app.mount("/", StaticFiles(directory="frontend/dist", html=True), name="frontend")

if __name__ == "__main__":
    import uvicorn
    import os
    
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", 8003))
    
    uvicorn.run(app, host=host, port=port)