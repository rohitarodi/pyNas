import React, { useState, useCallback } from 'react'
import { useDropzone } from 'react-dropzone'
import './PhotoUpload.css'

const PhotoUpload = ({ onUploadSuccess, token }) => {
  const [uploading, setUploading] = useState(false)
  const [uploadProgress, setUploadProgress] = useState({})

  const onDrop = useCallback(async (acceptedFiles) => {
    if (acceptedFiles.length === 0) return

    setUploading(true)
    const formData = new FormData()
    
    acceptedFiles.forEach((file) => {
      formData.append('files', file)
    })

    try {
      const response = await fetch('/api/upload', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`
        },
        body: formData,
      })

      if (response.ok) {
        const result = await response.json()
        console.log('Upload successful:', result)
        onUploadSuccess()
        
        // Show success message
        alert(`Successfully uploaded ${result.photos.length} photos!`)
      } else {
        const error = await response.json()
        console.error('Upload failed:', error)
        alert('Upload failed: ' + error.detail)
      }
    } catch (error) {
      console.error('Upload error:', error)
      alert('Upload failed: ' + error.message)
    } finally {
      setUploading(false)
      setUploadProgress({})
    }
  }, [onUploadSuccess])

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'image/*': ['.jpeg', '.jpg', '.png', '.gif', '.bmp', '.webp']
    },
    multiple: true,
    disabled: uploading
  })

  return (
    <div className="upload-container">
      <div
        {...getRootProps()}
        className={`dropzone ${isDragActive ? 'active' : ''} ${uploading ? 'uploading' : ''}`}
      >
        <input {...getInputProps()} />
        
        {uploading ? (
          <div className="upload-status">
            <div className="spinner"></div>
            <p>Uploading and processing photos...</p>
            <p className="upload-note">This may take a moment while we extract metadata and detect faces</p>
          </div>
        ) : (
          <div className="upload-prompt">
            <div className="upload-icon">📤</div>
            <h3>Upload Your Photos</h3>
            <p>
              {isDragActive
                ? 'Drop the photos here...'
                : 'Drag & drop photos here, or click to select files'}
            </p>
            <p className="upload-info">
              Supports: JPEG, PNG, GIF, BMP, WebP • Multiple files supported
            </p>
          </div>
        )}
      </div>
    </div>
  )
}

export default PhotoUpload