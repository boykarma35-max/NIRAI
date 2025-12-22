import React, { useState } from 'react';
import apiService from '../services/api';
import { useJobStatus } from '../hooks/useJobStatus';
import '../styles/ImageToVideoForm.css';

const ImageToVideoForm = () => {
  const [file, setFile] = useState(null);
  const [fileName, setFileName] = useState('');
  const [motionIntensity, setMotionIntensity] = useState(0.5);
  const [duration, setDuration] = useState(5);
  const [fps, setFps] = useState(24);
  const [priority, setPriority] = useState('medium');
  const [jobId, setJobId] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);

  const { status, progress } = useJobStatus(jobId, 2000);

  const handleFileChange = (e) => {
    const selectedFile = e.target.files[0];
    if (selectedFile) {
      setFile(selectedFile);
      setFileName(selectedFile.name);
      setError(null);
    }
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    e.currentTarget.classList.add('dragover');
  };

  const handleDragLeave = (e) => {
    e.currentTarget.classList.remove('dragover');
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.currentTarget.classList.remove('dragover');
    const droppedFile = e.dataTransfer.files[0];
    if (droppedFile) {
      setFile(droppedFile);
      setFileName(droppedFile.name);
      setError(null);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!file) {
      setError('Please select an image file');
      return;
    }

    try {
      setLoading(true);
      setError(null);
      setSuccess(null);

      const formData = new FormData();
      formData.append('file', file);

      const response = await apiService.imageToVideo(
        formData,
        parseFloat(motionIntensity),
        parseInt(duration),
        parseInt(fps),
        priority
      );

      setJobId(response.job_id);
      setSuccess(`Video generation started! Job ID: ${response.job_id}`);
      setFile(null);
      setFileName('');
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'completed':
        return 'success';
      case 'processing':
        return 'info';
      case 'pending':
        return 'warning';
      case 'failed':
        return 'danger';
      default:
        return 'pending';
    }
  };

  return (
    <div className="container container-sm">
      <h2>Image to Video Generation</h2>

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

      {jobId && status && (
        <div className="job-status-container">
          <h3>Job Status</h3>
          <div className="status-info">
            <p className="text-muted">Job ID: {jobId}</p>
            <div className="status-row">
              <span>Status:</span>
              <span className={`badge badge-${getStatusColor(status)}`}>
                <span className={`status-dot ${status}`}></span>
                {status.charAt(0).toUpperCase() + status.slice(1)}
              </span>
            </div>
            {status === 'processing' && (
              <div>
                <div className="progress-text">Progress: {progress}%</div>
                <div className="progress-bar">
                  <div
                    className="progress-fill"
                    style={{ width: `${progress}%` }}
                  ></div>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {!jobId ? (
        <form onSubmit={handleSubmit} className="form-container">
          <div className="form-group">
            <label>Image File</label>
            <div
              className="file-input-label"
              onDragOver={handleDragOver}
              onDragLeave={handleDragLeave}
              onDrop={handleDrop}
            >
              <input
                type="file"
                id="image-file"
                accept="image/*"
                onChange={handleFileChange}
              />
              <label htmlFor="image-file" style={{ cursor: 'pointer' }}>
                {fileName ? (
                  <div>
                    <p>📁 {fileName}</p>
                    <p className="file-name">Click to change or drag and drop</p>
                  </div>
                ) : (
                  <div>
                    <p>📁 Drag and drop your image here</p>
                    <p className="file-name">or click to select a file</p>
                  </div>
                )}
              </label>
            </div>
          </div>

          <div className="form-group">
            <label htmlFor="motion">
              Motion Intensity: {motionIntensity.toFixed(1)}
            </label>
            <input
              type="range"
              id="motion"
              min="0"
              max="1"
              step="0.1"
              value={motionIntensity}
              onChange={(e) => setMotionIntensity(e.target.value)}
            />
            <p className="text-muted">Lower = subtle movement, Higher = intense motion</p>
          </div>

          <div className="form-group">
            <label htmlFor="duration">Duration (seconds): {duration}</label>
            <input
              type="range"
              id="duration"
              min="1"
              max="60"
              step="1"
              value={duration}
              onChange={(e) => setDuration(e.target.value)}
            />
            <p className="text-muted">1-60 seconds</p>
          </div>

          <div className="form-group">
            <label htmlFor="fps">FPS (Frames Per Second): {fps}</label>
            <input
              type="range"
              id="fps"
              min="1"
              max="60"
              step="1"
              value={fps}
              onChange={(e) => setFps(e.target.value)}
            />
            <p className="text-muted">1-60 fps</p>
          </div>

          <div className="form-group">
            <label htmlFor="priority">Priority</label>
            <select
              id="priority"
              value={priority}
              onChange={(e) => setPriority(e.target.value)}
            >
              <option value="low">Low</option>
              <option value="medium">Medium</option>
              <option value="high">High</option>
            </select>
          </div>

          <button
            type="submit"
            className="btn btn-primary"
            disabled={loading || !file}
          >
            {loading ? (
              <>
                <span className="spinner"></span>
                Generating...
              </>
            ) : (
              <>
                🎬 Generate Video
              </>
            )}
          </button>
        </form>
      ) : (
        <div className="text-center">
          {status === 'completed' ? (
            <button
              className="btn btn-success"
              onClick={() => {
                setJobId(null);
                setFile(null);
                setFileName('');
              }}
            >
              ✓ Create Another Video
            </button>
          ) : status === 'failed' ? (
            <button
              className="btn btn-warning"
              onClick={() => {
                setJobId(null);
                setError(null);
                setSuccess(null);
              }}
            >
              Try Again
            </button>
          ) : (
            <p className="text-muted">Please wait while your video is being generated...</p>
          )}
        </div>
      )}
    </div>
  );
};

export default ImageToVideoForm;
