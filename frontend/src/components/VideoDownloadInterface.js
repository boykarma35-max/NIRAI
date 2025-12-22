import React, { useState } from 'react';
import apiService from '../services/api';
import '../styles/VideoDownloadInterface.css';

const VideoDownloadInterface = () => {
  const [videoId, setVideoId] = useState('');
  const [videoInput, setVideoInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);
  const [searched, setSearched] = useState(false);

  const handleSearch = (e) => {
    e.preventDefault();
    if (videoInput.trim()) {
      setVideoId(videoInput.trim());
      setVideoInput('');
      setError(null);
      setSearched(true);
    } else {
      setError('Please enter a video ID');
    }
  };

  const handleDownload = async () => {
    if (!videoId) {
      setError('No video ID selected');
      return;
    }

    try {
      setLoading(true);
      setError(null);
      const blob = await apiService.downloadVideo(videoId);

      // Create a download link
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `video-${videoId}.mp4`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);

      setSuccess('Video downloaded successfully!');
      setTimeout(() => setSuccess(null), 3000);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleClear = () => {
    setVideoId('');
    setVideoInput('');
    setError(null);
    setSearched(false);
    setSuccess(null);
  };

  const downloadExampleVideos = [
    { id: 'example-1', name: 'Example Video 1', duration: '5 seconds', size: '2.4 MB' },
    { id: 'example-2', name: 'Example Video 2', duration: '10 seconds', size: '4.8 MB' },
    { id: 'example-3', name: 'Example Video 3', duration: '5 seconds', size: '2.1 MB' },
  ];

  return (
    <div className="container">
      <h2>Download Generated Content</h2>

      {error && (
        <div className="alert alert-danger">
          <span className="alert-icon">⚠️</span>
          <div>{error}</div>
        </div>
      )}

      {success && (
        <div className="alert alert-success">
          <span className="alert-icon">✓</span>
          <div>{success}</div>
        </div>
      )}

      <div className="download-form">
        <form onSubmit={handleSearch}>
          <div className="form-row">
            <div className="form-group flex-grow">
              <label htmlFor="video-id">Video or Image ID</label>
              <input
                type="text"
                id="video-id"
                placeholder="Enter your video or image ID..."
                value={videoInput}
                onChange={(e) => setVideoInput(e.target.value)}
              />
            </div>
            <button type="submit" className="btn btn-primary search-btn">
              🔍 Search
            </button>
          </div>
        </form>
      </div>

      {videoId && searched && (
        <div className="download-results">
          <div className="download-card">
            <div className="download-card-header">
              <div>
                <h3>Ready to Download</h3>
                <p className="text-muted">ID: {videoId}</p>
              </div>
              <button className="btn btn-outline" onClick={handleClear}>
                ✕ Clear
              </button>
            </div>

            <div className="download-info">
              <div className="info-item">
                <span className="info-label">Format:</span>
                <span className="info-value">Video (MP4)</span>
              </div>
              <div className="info-item">
                <span className="info-label">Status:</span>
                <span className="badge badge-success">
                  <span className="status-dot success"></span>
                  Ready
                </span>
              </div>
            </div>

            <div className="download-actions">
              <button
                onClick={handleDownload}
                className="btn btn-primary btn-large"
                disabled={loading}
              >
                {loading ? (
                  <>
                    <span className="spinner"></span>
                    Downloading...
                  </>
                ) : (
                  <>
                    ⬇️ Download Video
                  </>
                )}
              </button>
              <p className="text-muted download-note">
                Click the button above to download your generated video
              </p>
            </div>
          </div>
        </div>
      )}

      {!searched && (
        <>
          <div className="instruction-card">
            <h3>How to Download</h3>
            <ol className="instruction-list">
              <li>Generate a video or image using one of the creation tools</li>
              <li>You'll receive a <strong>Job ID</strong> when your job starts</li>
              <li>Once the job is <strong>completed</strong>, use the ID here to download</li>
              <li>Enter the ID above and click "Search" to download your content</li>
            </ol>
          </div>

          <div className="recent-downloads">
            <h3>Sample Downloads</h3>
            <p className="text-muted">Use these example IDs to test the download feature:</p>
            <div className="video-list">
              {downloadExampleVideos.map((video) => (
                <div key={video.id} className="video-item">
                  <div className="video-info">
                    <h4>{video.name}</h4>
                    <p className="text-muted">{video.duration} • {video.size}</p>
                  </div>
                  <button
                    className="btn btn-primary"
                    onClick={() => {
                      setVideoId(video.id);
                      setSearched(true);
                    }}
                  >
                    📥 Download
                  </button>
                </div>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  );
};

export default VideoDownloadInterface;
