# NIRAI Video Generation Frontend

A modern React-based frontend for the NIRAI video generation platform. This application provides a user-friendly interface for generating videos and images from images and text prompts.

## Features

- **Image to Video Generation**: Convert static images into dynamic videos with motion effects
- **Text to Video Generation**: Generate videos from text descriptions
- **Image Generation**: Create images from text prompts with various artistic styles
- **Job Status Tracking**: Monitor the progress of your generation requests in real-time
- **Video/Image Download**: Download your generated content once processing is complete
- **Responsive Design**: Works seamlessly on desktop, tablet, and mobile devices

## Technology Stack

- **React 18**: Frontend framework with functional components and hooks
- **React Router DOM**: Client-side routing
- **Vanilla CSS**: Custom styling without external CSS frameworks
- **Fetch API**: Communication with backend REST API

## Project Structure

```
frontend/
├── public/
│   ├── index.html
│   └── favicon.ico
├── src/
│   ├── components/
│   │   ├── ImageToVideoForm.js
│   │   ├── ImageToVideoForm.css
│   │   ├── TextToVideoForm.js
│   │   ├── TextToVideoForm.css
│   │   ├── ImageGenerationForm.js
│   │   ├── ImageGenerationForm.css
│   │   ├── JobStatusTracker.js
│   │   ├── JobStatusTracker.css
│   │   ├── VideoDownloadInterface.js
│   │   └── VideoDownloadInterface.css
│   ├── hooks/
│   │   └── useJobStatus.js
│   ├── services/
│   │   └── api.js
│   ├── styles/
│   │   └── App.css
│   ├── App.js
│   ├── index.js
│   ├── index.css
│   └── .env
├── .env.example
├── package.json
└── README.md
```

## Installation

1. **Install Dependencies**
   ```bash
   cd frontend
   npm install
   ```

2. **Configure Environment Variables**
   - Copy `.env.example` to `.env`
   - Update `REACT_APP_API_BASE_URL` if needed (default: `http://localhost:8000/api`)

3. **Start Development Server**
   ```bash
   npm start
   ```
   The app will open at `http://localhost:3000`

## Available Scripts

### Development
```bash
npm start
```
Runs the app in development mode with hot reloading.

### Production Build
```bash
npm run build
```
Builds the app for production to the `build` folder.

### Testing
```bash
npm test
```
Runs the test suite.

### Eject Configuration
```bash
npm run eject
```
⚠️ **Note**: This is a one-way operation. Once you eject, you can't go back!

## Components

### ImageToVideoForm
Converts image files to videos with customizable motion parameters.

**Features:**
- Drag-and-drop file upload
- Motion intensity control (0.0 - 1.0)
- Duration and FPS customization
- Priority level selection
- Real-time job status monitoring

### TextToVideoForm
Generates videos from text descriptions.

**Features:**
- Detailed text prompt input
- Suggested prompts for quick start
- Duration and FPS customization
- Priority level selection
- Real-time progress tracking

### ImageGenerationForm
Creates images from text descriptions with various artistic styles.

**Features:**
- Detailed prompt input
- Multiple style options (Realistic, Artistic, Cartoon, etc.)
- Suggested prompts
- Priority level selection
- Real-time generation tracking

### JobStatusTracker
Monitors the status of submitted jobs.

**Features:**
- Search jobs by ID
- Real-time status updates
- Progress bar for processing jobs
- Status descriptions and indicators
- Auto-refresh every 2 seconds

### VideoDownloadInterface
Download generated videos and images.

**Features:**
- Search for content by ID
- Download generated files
- Sample downloads for testing
- File information display
- Automated file naming

## Hooks

### useJobStatus
Custom hook for managing job status polling.

```javascript
const { status, progress, loading, error, refetch } = useJobStatus(jobId, pollingInterval);
```

**Parameters:**
- `jobId` (string): The job ID to track
- `pollingInterval` (number): Polling interval in milliseconds (default: 2000)

**Returns:**
- `status` (string): Current job status
- `progress` (number): Progress percentage
- `loading` (boolean): Loading state
- `error` (string): Error message
- `refetch` (function): Manual refetch function

## API Service

The `api.js` service provides methods for communicating with the backend:

```javascript
// Image to Video
apiService.imageToVideo(formData, motionIntensity, duration, fps, priority)

// Text to Video
apiService.textToVideo(prompt, duration, fps, priority)

// Image Generation
apiService.generateImage(prompt, style, priority)

// Job Status
apiService.getJobStatus(jobId)

// Download
apiService.downloadVideo(videoId)

// Health Check
apiService.healthCheck()
```

## Styling

The application uses vanilla CSS with:
- CSS variables for consistent theming
- Flexbox and Grid layouts
- Responsive design with media queries
- Smooth transitions and animations
- Accessible color contrasts

### Color Palette
- **Primary**: #6366f1 (Indigo)
- **Success**: #10b981 (Green)
- **Warning**: #f59e0b (Amber)
- **Danger**: #ef4444 (Red)
- **Info**: #3b82f6 (Blue)

## Environment Variables

Create a `.env` file in the frontend directory:

```env
# Backend API Base URL
REACT_APP_API_BASE_URL=http://localhost:8000/api
```

For production builds, update this to your production API URL.

## Backend Requirements

The frontend expects the backend API to be running with the following endpoints:

- `POST /api/image-to-video` - Image to video conversion
- `POST /api/text-to-video` - Text to video generation
- `POST /api/image-generation` - Image generation
- `GET /api/job-status/{job_id}` - Job status checking
- `GET /api/download/{video_id}` - File download
- `GET /api/health` - Health check

Ensure the backend is configured with CORS enabled for `http://localhost:3000`.

## Development Tips

1. **Console Logging**: Use browser DevTools to debug API calls and state changes
2. **Network Tab**: Monitor API requests in the Network tab
3. **React DevTools**: Install the React DevTools browser extension for component inspection
4. **API Testing**: Use the Swagger UI at `http://localhost:8000/api/docs` to test backend endpoints

## Performance Optimization

- Components use React hooks for efficient re-rendering
- useJobStatus hook implements polling with cleanup
- File uploads are handled efficiently with FormData
- CSS is optimized with minimal specificity and no unused styles

## Browser Support

- Chrome (latest)
- Firefox (latest)
- Safari (latest)
- Edge (latest)

## Troubleshooting

### API Connection Error
- Ensure backend is running on `http://localhost:8000`
- Check CORS configuration in backend
- Verify `REACT_APP_API_BASE_URL` is correct

### File Upload Issues
- Check file size limits (default 100MB)
- Verify file format (JPG, PNG, GIF for images)
- Check browser file upload restrictions

### Download Not Working
- Verify job is in 'completed' status
- Check browser download settings
- Ensure pop-ups are not blocked

## License

This project is part of the NIRAI Video Generation Platform.

## Support

For issues and questions, please refer to the main project documentation or contact the development team.
