import { useState, useEffect, useCallback } from 'react';
import apiService from '../services/api';

export const useJobStatus = (jobId, pollingInterval = 2000) => {
  const [status, setStatus] = useState(null);
  const [progress, setProgress] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const fetchStatus = useCallback(async () => {
    if (!jobId) return;

    try {
      setLoading(true);
      const response = await apiService.getJobStatus(jobId);
      setStatus(response.status);
      setProgress(response.progress || 0);
      setError(null);
      return response;
    } catch (err) {
      setError(err.message);
      console.error('Error fetching job status:', err);
    } finally {
      setLoading(false);
    }
  }, [jobId]);

  useEffect(() => {
    if (!jobId) return;

    // Fetch immediately
    fetchStatus();

    // Set up polling
    const interval = setInterval(fetchStatus, pollingInterval);

    return () => clearInterval(interval);
  }, [jobId, fetchStatus, pollingInterval]);

  return { status, progress, loading, error, refetch: fetchStatus };
};
