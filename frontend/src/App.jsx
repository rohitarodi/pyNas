import React, { useState, useEffect } from 'react'
import PhotoUpload from './components/PhotoUpload'
import PhotoGallery from './components/PhotoGallery'
import './App.css'

function App() {
  const [photos, setPhotos] = useState([])
  const [loading, setLoading] = useState(false)
  const [selectedPhotos, setSelectedPhotos] = useState([])
  const [storageInfo, setStorageInfo] = useState(null)
  const [selectionMode, setSelectionMode] = useState(false)

  const fetchPhotos = async () => {
    try {
      setLoading(true)
      const response = await fetch('/api/photos')
      const data = await response.json()
      setPhotos(data.photos || [])
    } catch (error) {
      console.error('Error fetching photos:', error)
    } finally {
      setLoading(false)
    }
  }

  const fetchStorageInfo = async () => {
    try {
      const response = await fetch('/api/storage')
      const data = await response.json()
      setStorageInfo(data)
    } catch (error) {
      console.error('Error fetching storage info:', error)
    }
  }

  useEffect(() => {
    fetchPhotos()
    fetchStorageInfo()
  }, [])

  const handleUploadSuccess = () => {
    fetchPhotos()
    fetchStorageInfo()
  }

  const handleSelectPhoto = (photoId) => {
    setSelectedPhotos(prev => 
      prev.includes(photoId) 
        ? prev.filter(id => id !== photoId)
        : [...prev, photoId]
    )
  }

  const handleSelectAll = () => {
    if (selectedPhotos.length === photos.length) {
      setSelectedPhotos([])
    } else {
      setSelectedPhotos(photos.map(photo => photo.id))
    }
  }

  const handleBulkDelete = async () => {
    if (selectedPhotos.length === 0) return
    
    if (!confirm(`Are you sure you want to delete ${selectedPhotos.length} photos?`)) return

    try {
      const response = await fetch('/api/photos/bulk-delete', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ photo_ids: selectedPhotos })
      })
      
      if (response.ok) {
        setSelectedPhotos([])
        setSelectionMode(false)
        fetchPhotos()
        fetchStorageInfo()
        alert('Photos deleted successfully!')
      } else {
        alert('Error deleting photos')
      }
    } catch (error) {
      console.error('Error deleting photos:', error)
      alert('Error deleting photos')
    }
  }

  const handleBulkDownload = async () => {
    if (selectedPhotos.length === 0) return

    try {
      const response = await fetch('/api/photos/bulk-download', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ photo_ids: selectedPhotos })
      })
      
      if (response.ok) {
        const blob = await response.blob()
        const url = window.URL.createObjectURL(blob)
        const a = document.createElement('a')
        a.href = url
        a.download = `photos_${new Date().toISOString().slice(0,19).replace(/:/g, '-')}.zip`
        document.body.appendChild(a)
        a.click()
        document.body.removeChild(a)
        window.URL.revokeObjectURL(url)
      } else {
        alert('Error downloading photos')
      }
    } catch (error) {
      console.error('Error downloading photos:', error)
      alert('Error downloading photos')
    }
  }

  const handleDeletePhoto = async (photoId) => {
    if (!confirm('Are you sure you want to delete this photo?')) return

    try {
      const response = await fetch(`/api/photo/${photoId}`, {
        method: 'DELETE'
      })
      
      if (response.ok) {
        fetchPhotos()
        fetchStorageInfo()
        alert('Photo deleted successfully!')
      } else {
        alert('Error deleting photo')
      }
    } catch (error) {
      console.error('Error deleting photo:', error)
      alert('Error deleting photo')
    }
  }

  return (
    <div className="app">
      <div className="container">
        <div className="header">
          <div className="header-content">
            <div>
              <h1>📸 PyNAS Photo Server - Ultra Lite</h1>
              <p>Upload and organize your photos with metadata extraction</p>
              {storageInfo && (
                <div className="storage-info">
                  <div className="storage-bar">
                    <div 
                      className="storage-used" 
                      style={{ width: `${storageInfo.usage_percent}%` }}
                    ></div>
                  </div>
                  <p className="storage-text">
                    📁 Storage: {storageInfo.used} / {storageInfo.total} used ({storageInfo.usage_percent}%) 
                    • 📷 Photos: {storageInfo.photos_size}
                  </p>
                </div>
              )}
            </div>
          </div>
        </div>
        
        <PhotoUpload onUploadSuccess={handleUploadSuccess} />
        
        <div className="gallery-section">
          <div className="gallery-header">
            <h2>Your Photos ({photos.length})</h2>
            <div className="gallery-controls">
              <button 
                className={`btn ${selectionMode ? 'btn-secondary' : 'btn-primary'}`}
                onClick={() => {
                  setSelectionMode(!selectionMode)
                  setSelectedPhotos([])
                }}
              >
                {selectionMode ? 'Cancel Selection' : 'Select Photos'}
              </button>
              
              {selectionMode && (
                <>
                  <button className="btn btn-secondary" onClick={handleSelectAll}>
                    {selectedPhotos.length === photos.length ? 'Deselect All' : 'Select All'}
                  </button>
                  
                  {selectedPhotos.length > 0 && (
                    <>
                      <button className="btn btn-success" onClick={handleBulkDownload}>
                        Download ({selectedPhotos.length})
                      </button>
                      <button className="btn btn-danger" onClick={handleBulkDelete}>
                        Delete ({selectedPhotos.length})
                      </button>
                    </>
                  )}
                </>
              )}
            </div>
          </div>
          
          {loading ? (
            <div className="loading">Loading photos...</div>
          ) : (
            <PhotoGallery 
              photos={photos} 
              selectionMode={selectionMode}
              selectedPhotos={selectedPhotos}
              onSelectPhoto={handleSelectPhoto}
              onDeletePhoto={handleDeletePhoto}
            />
          )}
        </div>
      </div>
    </div>
  )
}

export default App