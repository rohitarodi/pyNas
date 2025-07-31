import os
import uuid
from pathlib import Path
from PIL import Image
from PIL.ExifTags import TAGS
import exifread
from datetime import datetime
from typing import Optional, Tuple
import json
import cv2
import numpy as np

class PhotoService:
    def __init__(self, upload_dir: str = "uploads"):
        self.upload_dir = Path(upload_dir)
        self.upload_dir.mkdir(exist_ok=True)
        
        # Create subdirectories
        (self.upload_dir / "photos").mkdir(exist_ok=True)
        (self.upload_dir / "thumbnails").mkdir(exist_ok=True)
    
    def save_photo(self, file_content: bytes, original_filename: str) -> Tuple[str, str]:
        """Save photo and return (filename, file_path)"""
        file_extension = Path(original_filename).suffix.lower()
        unique_filename = f"{uuid.uuid4()}{file_extension}"
        file_path = self.upload_dir / "photos" / unique_filename
        
        with open(file_path, "wb") as f:
            f.write(file_content)
        
        return unique_filename, str(file_path)
    
    def extract_exif_data(self, file_path: str) -> dict:
        """Extract EXIF data from image"""
        exif_data = {}
        
        try:
            with open(file_path, 'rb') as f:
                tags = exifread.process_file(f)
                
                # Extract common EXIF data
                if 'EXIF DateTimeOriginal' in tags:
                    date_str = str(tags['EXIF DateTimeOriginal'])
                    try:
                        exif_data['taken_date'] = datetime.strptime(date_str, '%Y:%m:%d %H:%M:%S')
                    except:
                        pass
                
                if 'Image Make' in tags:
                    exif_data['camera_make'] = str(tags['Image Make'])
                
                if 'Image Model' in tags:
                    exif_data['camera_model'] = str(tags['Image Model'])
                
                # GPS coordinates
                if 'GPS GPSLatitude' in tags and 'GPS GPSLongitude' in tags:
                    lat = self._convert_gps_coordinate(tags['GPS GPSLatitude'], tags.get('GPS GPSLatitudeRef'))
                    lon = self._convert_gps_coordinate(tags['GPS GPSLongitude'], tags.get('GPS GPSLongitudeRef'))
                    if lat and lon:
                        exif_data['latitude'] = lat
                        exif_data['longitude'] = lon
        
        except Exception as e:
            print(f"Error extracting EXIF: {e}")
        
        # Get image dimensions
        try:
            with Image.open(file_path) as img:
                exif_data['width'] = img.width
                exif_data['height'] = img.height
        except Exception as e:
            print(f"Error getting image dimensions: {e}")
        
        return exif_data
    
    def _convert_gps_coordinate(self, coord, ref):
        """Convert GPS coordinate to decimal degrees"""
        try:
            degrees = float(coord.values[0])
            minutes = float(coord.values[1])
            seconds = float(coord.values[2])
            
            decimal = degrees + (minutes / 60.0) + (seconds / 3600.0)
            
            if ref and str(ref) in ['S', 'W']:
                decimal = -decimal
            
            return decimal
        except:
            return None
    
    def detect_faces(self, file_path: str) -> Tuple[int, str]:
        """Detect faces in image and return count and face data"""
        try:
            # Load the cascade classifier
            face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
            
            # Read the image
            img = cv2.imread(file_path)
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            
            # Detect faces
            faces = face_cascade.detectMultiScale(gray, 1.1, 4)
            
            # Convert to list for JSON serialization
            face_data = []
            for (x, y, w, h) in faces:
                face_data.append({
                    'x': int(x),
                    'y': int(y),
                    'width': int(w),
                    'height': int(h)
                })
            
            return len(faces), json.dumps(face_data)
        
        except Exception as e:
            print(f"Error detecting faces: {e}")
            return 0, "[]"
    
    def create_thumbnail(self, file_path: str, filename: str, size: Tuple[int, int] = (300, 300)):
        """Create thumbnail for image"""
        try:
            thumbnail_path = self.upload_dir / "thumbnails" / filename
            
            with Image.open(file_path) as img:
                img.thumbnail(size, Image.Resampling.LANCZOS)
                img.save(thumbnail_path, optimize=True, quality=85)
            
            return str(thumbnail_path)
        except Exception as e:
            print(f"Error creating thumbnail: {e}")
            return None