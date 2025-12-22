import React, { useState } from 'react';
import { useJobStatus } from '../hooks/useJobStatus';
import '../styles/JobStatusTracker.css';

const JobStatusTracker = () => {
  const [jobId, setJobId] = useState('');
  const [jobInput, setJobInput] = useState('');
  const [error, setError] = useState(null);
  const [searched, setSearched] = useState(false);

  const { status, progress, loading, error: statusError } = useJobStatus(jobId, 2000);

  const handleSearch = (e) => {
    e.preventDefault();
    if (jobInput.trim()) {
      setJobId(jobInput.trim());
      setJobInput('');
      setError(null);
      setSearched(true);
    } else {
      setError('Please enter a job ID');
    }
  };

  const handleClear = () => {
    setJobId('');
    setJobInput('');
    setError(null);
    setSearched(false);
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

  const getStatusDescription = (status) => {
    const descriptions = {
      pending: 'Your job is waiting to be processed',
      processing: 'Your job is currently being processed',
      completed: 'Your job has been completed successfully',
      failed: 'Your job encountered an error',
    };
    return descriptions[status] || 'Unknown status';
  };

  return (
    <div className="container">
      <h2>Job Status Tracker</h2>

      <div className="tracker-form">
        <form onSubmit={handleSearch}>
          <div className="form-row">
            <div className="form-group flex-grow">
              <label htmlFor="job-id">Job ID</label>
              <input
                type="text"
                id="job-id"
                placeholder="Enter your job ID..."
                value={jobInput}
                onChange={(e) => setJobInput(e.target.value)}
              />
            </div>
            <button type="submit" className="btn btn-primary search-btn">
              🔍 Search
            </button>
          </div>
        </form>

        {error && (
          <div className="alert alert-danger">
            <span className="alert-icon">⚠️</span>
            <div>{error}</div>
          </div>
        )}

        {statusError && searched && (
          <div className="alert alert-danger">
            <span className="alert-icon">⚠️</span>
            <div>{statusError}</div>
          </div>
        )}
      </div>

      {jobId && searched && (
        <div className="tracker-results">
          <div className="status-card">
            <div className="status-card-header">
              <h3>Job Details</h3>
              <button className="btn btn-outline" onClick={handleClear}>
                ✕ Clear
              </button>
            </div>

            {loading && !status ? (
              <div className="loading-state">
                <div className="spinner-lg"></div>
                <p className="text-muted">Fetching job status...</p>
              </div>
            ) : status ? (
              <div className="status-details">
                <div className="detail-row">
                  <span className="detail-label">Job ID:</span>
                  <span className="detail-value monospace">{jobId}</span>
                </div>

                <div className="detail-row">
                  <span className="detail-label">Status:</span>
                  <span className={`badge badge-${getStatusColor(status)}`}>
                    <span className={`status-dot ${status}`}></span>
                    {status.charAt(0).toUpperCase() + status.slice(1)}
                  </span>
                </div>

                <div className="detail-row">
                  <span className="detail-label">Description:</span>
                  <span className="detail-value text-muted">
                    {getStatusDescription(status)}
                  </span>
                </div>

                {status === 'processing' && (
                  <div className="progress-section">
                    <div className="progress-text">Progress: {progress}%</div>
                    <div className="progress-bar">
                      <div
                        className="progress-fill"
                        style={{ width: `${progress}%` }}
                      ></div>
                    </div>
                  </div>
                )}

                {status === 'completed' && (
                  <div className="success-section">
                    <div className="alert alert-success">
                      <span className="alert-icon">✓</span>
                      <div>Your job has been completed! You can now download your result.</div>
                    </div>
                  </div>
                )}

                {status === 'failed' && (
                  <div className="error-section">
                    <div className="alert alert-danger">
                      <span className="alert-icon">✕</span>
                      <div>Your job failed to process. Please try again.</div>
                    </div>
                  </div>
                )}
              </div>
            ) : null}
          </div>
        </div>
      )}

      {searched && !jobId && (
        <div className="empty-state">
          <p className="text-muted">Enter a job ID to track the status of your generation request.</p>
        </div>
      )}

      {!searched && (
        <div className="info-card">
          <h3>How it works</h3>
          <ol className="info-list">
            <li>When you submit a generation request, you'll receive a <strong>Job ID</strong></li>
            <li>Use this tracker to monitor the progress of your job in real-time</li>
            <li>Once completed, you can download your generated video or image</li>
            <li>Jobs are automatically cleaned up after a period of time</li>
          </ol>
        </div>
      )}
    </div>
  );
};

export default JobStatusTracker;
