import React, { useState, useEffect } from 'react'
import PhotoUpload from './components/PhotoUpload'
import PhotoGallery from './components/PhotoGallery'
import Login from './components/Login'
import './App.css'

function App() {
  const [photos, setPhotos] = useState([])
  const [loading, setLoading] = useState(false)
  const [isAuthenticated, setIsAuthenticated] = useState(false)
  const [token, setToken] = useState(null)

  useEffect(() => {
    const savedToken = localStorage.getItem('token')
    if (savedToken) {
      setToken(savedToken)
      setIsAuthenticated(true)
    }
  }, [])

  const fetchPhotos = async () => {
    try {
      setLoading(true)
      const response = await fetch('/api/photos', {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      })
      
      if (response.status === 401) {
        handleLogout()
        return
      }
      
      const data = await response.json()
      setPhotos(data.photos || [])
    } catch (error) {
      console.error('Error fetching photos:', error)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (isAuthenticated && token) {
      fetchPhotos()
    }
  }, [isAuthenticated, token])

  const handleLogin = (accessToken) => {
    setToken(accessToken)
    setIsAuthenticated(true)
  }

  const handleLogout = () => {
    localStorage.removeItem('token')
    setToken(null)
    setIsAuthenticated(false)
    setPhotos([])
  }

  const handleUploadSuccess = () => {
    fetchPhotos()
  }

  if (!isAuthenticated) {
    return <Login onLogin={handleLogin} />
  }

  return (
    <div className="app">
      <div className="container">
        <div className="header">
          <div className="header-content">
            <div>
              <h1>📸 PyNAS Photo Server</h1>
              <p>Upload and organize your photos with metadata extraction and face detection</p>
            </div>
            <button onClick={handleLogout} className="logout-button">
              Logout
            </button>
          </div>
        </div>
        
        <PhotoUpload onUploadSuccess={handleUploadSuccess} token={token} />
        
        <div className="gallery-section">
          <h2>Your Photos ({photos.length})</h2>
          {loading ? (
            <div className="loading">Loading photos...</div>
          ) : (
            <PhotoGallery photos={photos} />
          )}
        </div>
      </div>
    </div>
  )
}

export default App