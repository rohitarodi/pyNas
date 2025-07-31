import React from 'react'
import './PhotoModal.css'

const PhotoModal = ({ photo, onClose }) => {
  const formatDate = (dateString) => {
    if (!dateString) return 'Unknown date'
    return new Date(dateString).toLocaleString()
  }

  const formatFileSize = (bytes) => {
    if (bytes === 0) return '0 Bytes'
    const k = 1024
    const sizes = ['Bytes', 'KB', 'MB', 'GB']
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
  }

  const handleBackdropClick = (e) => {
    if (e.target === e.currentTarget) {
      onClose()
    }
  }

  return (
    <div className="modal-backdrop" onClick={handleBackdropClick}>
      <div className="modal-content">
        <button className="modal-close" onClick={onClose}>
          ✕
        </button>
        
        <div className="modal-image-container">
          <img
            src={photo.image_url}
            alt={photo.original_filename}
            className="modal-image"
          />
        </div>
        
        <div className="modal-info">
          <h2 className="modal-title">{photo.original_filename}</h2>
          
          <div className="modal-metadata">
            <div className="metadata-section">
              <h3>📋 File Information</h3>
              <div className="metadata-grid">
                <div className="metadata-item">
                  <span className="label">File Size:</span>
                  <span className="value">{formatFileSize(photo.file_size)}</span>
                </div>
                <div className="metadata-item">
                  <span className="label">Dimensions:</span>
                  <span className="value">{photo.width} × {photo.height}</span>
                </div>
                <div className="metadata-item">
                  <span className="label">Upload Date:</span>
                  <span className="value">{formatDate(photo.upload_date)}</span>
                </div>
                {photo.taken_date && (
                  <div className="metadata-item">
                    <span className="label">Photo Taken:</span>
                    <span className="value">{formatDate(photo.taken_date)}</span>
                  </div>
                )}
              </div>
            </div>

            {(photo.camera_make || photo.camera_model) && (
              <div className="metadata-section">
                <h3>📸 Camera Information</h3>
                <div className="metadata-grid">
                  {photo.camera_make && (
                    <div className="metadata-item">
                      <span className="label">Make:</span>
                      <span className="value">{photo.camera_make}</span>
                    </div>
                  )}
                  {photo.camera_model && (
                    <div className="metadata-item">
                      <span className="label">Model:</span>
                      <span className="value">{photo.camera_model}</span>
                    </div>
                  )}
                </div>
              </div>
            )}

            {(photo.latitude && photo.longitude) && (
              <div className="metadata-section">
                <h3>📍 Location Information</h3>
                <div className="metadata-grid">
                  <div className="metadata-item">
                    <span className="label">Latitude:</span>
                    <span className="value">{photo.latitude.toFixed(6)}</span>
                  </div>
                  <div className="metadata-item">
                    <span className="label">Longitude:</span>
                    <span className="value">{photo.longitude.toFixed(6)}</span>
                  </div>
                  <div className="metadata-item">
                    <span className="label">Maps:</span>
                    <span className="value">
                      <a 
                        href={`https://www.google.com/maps?q=${photo.latitude},${photo.longitude}`}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="maps-link"
                      >
                        View on Google Maps
                      </a>
                    </span>
                  </div>
                </div>
              </div>
            )}

            <div className="metadata-section">
              <h3>🤖 AI Analysis</h3>
              <div className="metadata-grid">
                <div className="metadata-item">
                  <span className="label">Faces Detected:</span>
                  <span className="value">
                    {photo.faces_detected > 0 ? `${photo.faces_detected} face(s)` : 'No faces detected'}
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

export default PhotoModal