const API_BASE_URL = process.env.REACT_APP_API_BASE_URL || 'http://localhost:8000/api';

class APIService {
  // Image to Video
  async imageToVideo(formData, motionIntensity, duration, fps, priority = 'medium') {
    try {
      const params = new URLSearchParams();
      params.append('motion_intensity', motionIntensity);
      params.append('duration', duration);
      params.append('fps', fps);
      params.append('priority', priority);

      const response = await fetch(
        `${API_BASE_URL}/image-to-video?${params.toString()}`,
        {
          method: 'POST',
          body: formData,
        }
      );

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.message || 'Image to video conversion failed');
      }

      return await response.json();
    } catch (error) {
      throw error;
    }
  }

  // Text to Video
  async textToVideo(prompt, duration = 5, fps = 24, priority = 'medium') {
    try {
      const params = new URLSearchParams();
      params.append('prompt', prompt);
      params.append('duration', duration);
      params.append('fps', fps);
      params.append('priority', priority);

      const response = await fetch(
        `${API_BASE_URL}/text-to-video?${params.toString()}`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
        }
      );

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.message || 'Text to video generation failed');
      }

      return await response.json();
    } catch (error) {
      throw error;
    }
  }

  // Image Generation
  async generateImage(prompt, style = 'realistic', priority = 'medium') {
    try {
      const params = new URLSearchParams();
      params.append('prompt', prompt);
      params.append('style', style);
      params.append('priority', priority);

      const response = await fetch(
        `${API_BASE_URL}/image-generation?${params.toString()}`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
        }
      );

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.message || 'Image generation failed');
      }

      return await response.json();
    } catch (error) {
      throw error;
    }
  }

  // Get Job Status
  async getJobStatus(jobId) {
    try {
      const response = await fetch(`${API_BASE_URL}/job-status/${jobId}`);

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.message || 'Failed to fetch job status');
      }

      return await response.json();
    } catch (error) {
      throw error;
    }
  }

  // Download Video
  async downloadVideo(videoId) {
    try {
      const response = await fetch(`${API_BASE_URL}/download/${videoId}`);

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.message || 'Failed to download video');
      }

      return response.blob();
    } catch (error) {
      throw error;
    }
  }

  // Health Check
  async healthCheck() {
    try {
      const response = await fetch(`${API_BASE_URL}/health`);

      if (!response.ok) {
        throw new Error('Health check failed');
      }

      return await response.json();
    } catch (error) {
      throw error;
    }
  }
}

export default new APIService();
