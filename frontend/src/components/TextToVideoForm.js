import React, { useState } from 'react';
import apiService from '../services/api';
import { useJobStatus } from '../hooks/useJobStatus';
import '../styles/TextToVideoForm.css';

const TextToVideoForm = () => {
  const [prompt, setPrompt] = useState('');
  const [duration, setDuration] = useState(5);
  const [fps, setFps] = useState(24);
  const [priority, setPriority] = useState('medium');
  const [jobId, setJobId] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);

  const { status, progress } = useJobStatus(jobId, 2000);

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!prompt.trim()) {
      setError('Please enter a description for your video');
      return;
    }

    try {
      setLoading(true);
      setError(null);
      setSuccess(null);

      const response = await apiService.textToVideo(
        prompt,
        parseInt(duration),
        parseInt(fps),
        priority
      );

      setJobId(response.job_id);
      setSuccess(`Video generation started! Job ID: ${response.job_id}`);
      setPrompt('');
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

  const suggestedPrompts = [
    'A serene landscape with mountains and a sunset over water',
    'A busy city street with cars and pedestrians',
    'A forest with tall trees and sunlight streaming through',
    'An ocean wave crashing on a sandy beach',
    'A night sky filled with stars and northern lights',
  ];

  return (
    <div className="container container-sm">
      <h2>Text to Video Generation</h2>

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
            <label htmlFor="prompt">Video Description</label>
            <textarea
              id="prompt"
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              placeholder="Describe the video you want to generate..."
              rows="6"
            />
            <p className="text-muted">
              Be descriptive! Include details about the scene, mood, and any specific elements.
            </p>
          </div>

          <div className="suggested-prompts">
            <p className="suggested-title">Suggested prompts:</p>
            <div className="prompt-list">
              {suggestedPrompts.map((suggestion, index) => (
                <button
                  key={index}
                  type="button"
                  className="prompt-button"
                  onClick={() => setPrompt(suggestion)}
                >
                  {suggestion}
                </button>
              ))}
            </div>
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
            disabled={loading || !prompt.trim()}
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
                setPrompt('');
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

export default TextToVideoForm;
