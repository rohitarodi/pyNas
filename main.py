from fastapi import FastAPI, File, UploadFile, HTTPException, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from fastapi.security import HTTPBearer
from sqlalchemy.orm import Session
from pydantic import BaseModel
import os
import shutil
from pathlib import Path
from typing import List, Optional
import uuid
from datetime import datetime, timedelta

from models import create_tables, get_db, Photo
from photo_service import PhotoService
from auth import authenticate_user, create_access_token, verify_token, ACCESS_TOKEN_EXPIRE_MINUTES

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

class LoginRequest(BaseModel):
    username: str
    password: str

@app.get("/api/")
async def api_root():
    return {"message": "PyNAS Photo Server API", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

@app.post("/api/login")
async def login(login_data: LoginRequest):
    user = authenticate_user(login_data.username, login_data.password)
    if not user:
        raise HTTPException(
            status_code=401,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user["username"]}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@app.post("/api/upload")
async def upload_photos(files: List[UploadFile] = File(...), db: Session = Depends(get_db), current_user: str = Depends(verify_token)):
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
            
            # Detect faces
            faces_count, face_data = photo_service.detect_faces(file_path)
            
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
                faces_detected=faces_count,
                face_data=face_data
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
    db: Session = Depends(get_db),
    current_user: str = Depends(verify_token)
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
async def get_photo(photo_id: int, db: Session = Depends(get_db), current_user: str = Depends(verify_token)):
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