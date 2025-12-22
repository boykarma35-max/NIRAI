import React, { useState } from 'react';
import apiService from '../services/api';
import { useJobStatus } from '../hooks/useJobStatus';
import '../styles/ImageGenerationForm.css';

const ImageGenerationForm = () => {
  const [prompt, setPrompt] = useState('');
  const [style, setStyle] = useState('realistic');
  const [priority, setPriority] = useState('medium');
  const [jobId, setJobId] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);

  const { status, progress } = useJobStatus(jobId, 2000);

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!prompt.trim()) {
      setError('Please enter a description for your image');
      return;
    }

    try {
      setLoading(true);
      setError(null);
      setSuccess(null);

      const response = await apiService.generateImage(prompt, style, priority);

      setJobId(response.job_id);
      setSuccess(`Image generation started! Job ID: ${response.job_id}`);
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
    'A majestic eagle in flight against a blue sky',
    'A cozy coffee shop with warm lighting',
    'A futuristic cityscape at night',
    'A serene temple surrounded by cherry blossoms',
    'A underwater scene with colorful coral and fish',
  ];

  const styles = [
    { value: 'realistic', label: 'Realistic' },
    { value: 'artistic', label: 'Artistic' },
    { value: 'cartoon', label: 'Cartoon' },
    { value: 'digital-art', label: 'Digital Art' },
    { value: 'oil-painting', label: 'Oil Painting' },
    { value: 'watercolor', label: 'Watercolor' },
    { value: 'sketch', label: 'Sketch' },
    { value: 'anime', label: 'Anime' },
  ];

  return (
    <div className="container container-sm">
      <h2>Image Generation</h2>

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
            <label htmlFor="prompt">Image Description</label>
            <textarea
              id="prompt"
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              placeholder="Describe the image you want to generate..."
              rows="6"
            />
            <p className="text-muted">
              Be as detailed as possible. Include composition, colors, mood, and any specific elements.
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
            <label htmlFor="style">Style</label>
            <div className="style-grid">
              {styles.map((styleOption) => (
                <button
                  key={styleOption.value}
                  type="button"
                  className={`style-button ${style === styleOption.value ? 'active' : ''}`}
                  onClick={() => setStyle(styleOption.value)}
                >
                  {styleOption.label}
                </button>
              ))}
            </div>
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
                🎨 Generate Image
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
              ✓ Create Another Image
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
            <p className="text-muted">Please wait while your image is being generated...</p>
          )}
        </div>
      )}
    </div>
  );
};

export default ImageGenerationForm;
