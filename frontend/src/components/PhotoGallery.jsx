import React, { useState } from 'react'
import PhotoModal from './PhotoModal'
import './PhotoGallery.css'

const PhotoGallery = ({ photos, selectionMode, selectedPhotos, onSelectPhoto, onDeletePhoto }) => {
  const [selectedPhoto, setSelectedPhoto] = useState(null)
  const [modalOpen, setModalOpen] = useState(false)

  const openModal = (photo) => {
    if (selectionMode) return // Don't open modal in selection mode
    setSelectedPhoto(photo)
    setModalOpen(true)
  }

  const closeModal = () => {
    setModalOpen(false)
    setSelectedPhoto(null)
  }

  const formatDate = (dateString) => {
    if (!dateString) return 'Unknown date'
    return new Date(dateString).toLocaleDateString()
  }

  const formatFileSize = (bytes) => {
    if (bytes === 0) return '0 Bytes'
    const k = 1024
    const sizes = ['Bytes', 'KB', 'MB', 'GB']
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
  }

  if (photos.length === 0) {
    return (
      <div className="empty-gallery">
        <div className="empty-icon">📷</div>
        <h3>No photos yet</h3>
        <p>Upload some photos to get started!</p>
      </div>
    )
  }

  return (
    <>
      <div className="photo-gallery">
        {photos.map((photo) => (
          <div 
            key={photo.id} 
            className={`photo-card ${selectionMode ? 'selection-mode' : ''} ${selectedPhotos?.includes(photo.id) ? 'selected' : ''}`}
            onClick={() => {
              if (selectionMode) {
                onSelectPhoto(photo.id)
              } else {
                openModal(photo)
              }
            }}
          >
            {selectionMode && (
              <div className="selection-checkbox">
                <input 
                  type="checkbox" 
                  checked={selectedPhotos?.includes(photo.id) || false}
                  onChange={() => onSelectPhoto(photo.id)}
                  onClick={(e) => e.stopPropagation()}
                />
              </div>
            )}
            
            {!selectionMode && (
              <div className="photo-actions">
                <button 
                  className="delete-btn"
                  onClick={(e) => {
                    e.stopPropagation()
                    onDeletePhoto(photo.id)
                  }}
                  title="Delete photo"
                >
                  🗑️
                </button>
              </div>
            )}

            <div className="photo-thumbnail">
              <img
                src={photo.thumbnail_url}
                alt={photo.original_filename}
                loading="lazy"
              />
              {photo.faces_detected > 0 && (
                <div className="face-badge">
                  👤 {photo.faces_detected}
                </div>
              )}
            </div>
            <div className="photo-info">
              <h4 className="photo-name">{photo.original_filename}</h4>
              <div className="photo-details">
                <span className="photo-date">
                  📅 {formatDate(photo.taken_date || photo.upload_date)}
                </span>
                <span className="photo-size">
                  📏 {formatFileSize(photo.file_size)}
                </span>
                {photo.camera_make && (
                  <span className="photo-camera">
                    📸 {photo.camera_make} {photo.camera_model}
                  </span>
                )}
                {photo.latitude && photo.longitude && (
                  <span className="photo-location">
                    📍 GPS: {photo.latitude.toFixed(4)}, {photo.longitude.toFixed(4)}
                  </span>
                )}
              </div>
            </div>
          </div>
        ))}
      </div>

      {modalOpen && selectedPhoto && (
        <PhotoModal photo={selectedPhoto} onClose={closeModal} />
      )}
    </>
  )
}

export default PhotoGallery