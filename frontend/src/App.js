import React, { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, Link } from 'react-router-dom';
import './styles/App.css';

import ImageToVideoForm from './components/ImageToVideoForm';
import TextToVideoForm from './components/TextToVideoForm';
import ImageGenerationForm from './components/ImageGenerationForm';
import JobStatusTracker from './components/JobStatusTracker';
import VideoDownloadInterface from './components/VideoDownloadInterface';

import apiService from './services/api';

function App() {
  const [apiHealthy, setApiHealthy] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    checkApiHealth();
    const interval = setInterval(checkApiHealth, 30000); // Check every 30 seconds
    return () => clearInterval(interval);
  }, []);

  const checkApiHealth = async () => {
    try {
      await apiService.healthCheck();
      setApiHealthy(true);
      setLoading(false);
    } catch (error) {
      setApiHealthy(false);
      setLoading(false);
      console.error('API health check failed:', error);
    }
  };

  return (
    <Router>
      <div className="app">
        <nav>
          <ul>
            <li>
              <Link to="/">
                🎬 <span>Image to Video</span>
              </Link>
            </li>
            <li>
              <Link to="/text-to-video">
                ✍️ <span>Text to Video</span>
              </Link>
            </li>
            <li>
              <Link to="/image-generation">
                🎨 <span>Image Generation</span>
              </Link>
            </li>
            <li>
              <Link to="/job-status">
                📊 <span>Job Status</span>
              </Link>
            </li>
            <li>
              <Link to="/download">
                ⬇️ <span>Download</span>
              </Link>
            </li>
          </ul>
        </nav>

        <main>
          {!loading && (
            <>
              {!apiHealthy && (
                <div className="alert alert-danger">
                  <span className="alert-icon">⚠️</span>
                  <div>
                    <strong>API Connection Error:</strong> Unable to connect to the backend API. 
                    Please ensure the backend server is running at http://localhost:8000
                  </div>
                </div>
              )}

              <Routes>
                <Route path="/" element={<ImageToVideoForm />} />
                <Route path="/text-to-video" element={<TextToVideoForm />} />
                <Route path="/image-generation" element={<ImageGenerationForm />} />
                <Route path="/job-status" element={<JobStatusTracker />} />
                <Route path="/download" element={<VideoDownloadInterface />} />
              </Routes>
            </>
          )}
        </main>

        <footer style={{ padding: '2rem', textAlign: 'center', borderTop: '1px solid #e5e7eb', color: '#6b7280', fontSize: '0.875rem' }}>
          <p>NIRAI Video Generation Platform © 2024</p>
          <p>
            API Status: 
            {apiHealthy === null ? ' Loading...' : apiHealthy ? ' ✓ Online' : ' ✗ Offline'}
          </p>
        </footer>
      </div>
    </Router>
  );
}

export default App;
