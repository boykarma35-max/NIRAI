# NIRAI Frontend Components Documentation

## Components Overview

The React frontend is structured with modular, reusable components that handle different aspects of the video and image generation workflow.

## Component Architecture

### 1. **ImageToVideoForm** (`src/components/ImageToVideoForm.js`)

**Purpose**: Handles conversion of image files to videos with motion effects.

**Features**:
- Drag-and-drop file upload with visual feedback
- Motion intensity slider (0.0 - 1.0)
- Duration control (1-60 seconds)
- FPS (Frames Per Second) selection (1-60)
- Job priority selection (Low, Medium, High)
- Real-time job status tracking with progress bar
- Error handling and user feedback

**Props**: None

**State**:
- `file`: Selected image file
- `fileName`: Name of selected file
- `motionIntensity`: Motion parameter (0-1)
- `duration`: Video duration in seconds
- `fps`: Frames per second
- `priority`: Job priority level
- `jobId`: ID of submitted job
- `loading`: Request loading state
- `error`: Error message
- `success`: Success message

**Child Hook**: `useJobStatus`

**Styling**: `ImageToVideoForm.css`

---

### 2. **TextToVideoForm** (`src/components/TextToVideoForm.js`)

**Purpose**: Generates videos from text descriptions.

**Features**:
- Large textarea for detailed prompts
- 5 suggested prompts for quick start
- One-click prompt selection
- Duration and FPS customization
- Priority level selection
- Real-time generation tracking
- Progress visualization

**Props**: None

**State**:
- `prompt`: Text description for video
- `duration`: Video duration in seconds
- `fps`: Frames per second
- `priority`: Job priority level
- `jobId`: ID of submitted job
- `loading`: Request loading state
- `error`: Error message
- `success`: Success message

**Child Hook**: `useJobStatus`

**Styling**: `TextToVideoForm.css`

**Suggested Prompts**:
1. "A serene landscape with mountains and a sunset over water"
2. "A busy city street with cars and pedestrians"
3. "A forest with tall trees and sunlight streaming through"
4. "An ocean wave crashing on a sandy beach"
5. "A night sky filled with stars and northern lights"

---

### 3. **ImageGenerationForm** (`src/components/ImageGenerationForm.js`)

**Purpose**: Creates images from text prompts with various artistic styles.

**Features**:
- Detailed prompt textarea
- 8 style options (Realistic, Artistic, Cartoon, Digital Art, Oil Painting, Watercolor, Sketch, Anime)
- Suggested prompts for inspiration
- Style selection with active state indicator
- Priority level selection
- Real-time generation tracking

**Props**: None

**State**:
- `prompt`: Text description for image
- `style`: Selected artistic style
- `priority`: Job priority level
- `jobId`: ID of submitted job
- `loading`: Request loading state
- `error`: Error message
- `success`: Success message

**Child Hook**: `useJobStatus`

**Styling**: `ImageGenerationForm.css`

**Available Styles**:
- Realistic
- Artistic
- Cartoon
- Digital Art
- Oil Painting
- Watercolor
- Sketch
- Anime

---

### 4. **JobStatusTracker** (`src/components/JobStatusTracker.js`)

**Purpose**: Monitors and displays the status of submitted generation jobs.

**Features**:
- Search jobs by ID
- Real-time status updates (Pending, Processing, Completed, Failed)
- Progress bar for processing jobs
- Status indicators with color coding
- Automatic polling every 2 seconds
- Detailed job information display
- Helpful instructions for users
- Error handling and messaging

**Props**: None

**State**:
- `jobId`: Current job ID being tracked
- `jobInput`: Input field value
- `error`: Error message
- `searched`: Whether a search has been performed

**Child Hook**: `useJobStatus`

**Status Colors**:
- **Success** (Completed): Green
- **Info** (Processing): Blue
- **Warning** (Pending): Amber
- **Danger** (Failed): Red

**Styling**: `JobStatusTracker.css`

---

### 5. **VideoDownloadInterface** (`src/components/VideoDownloadInterface.js`)

**Purpose**: Provides interface for downloading generated videos and images.

**Features**:
- Search for content by ID
- Download generated files automatically
- Sample downloads for testing
- File information display (duration, size)
- Comprehensive instructions for users
- Automated file naming (video-{id}.mp4)
- Error handling and success feedback

**Props**: None

**State**:
- `videoId`: Current video ID to download
- `videoInput`: Input field value
- `loading`: Download loading state
- `error`: Error message
- `success`: Success message
- `searched`: Whether a search has been performed

**Child Hook**: None (uses direct API calls)

**Sample Videos** (for testing):
1. Example Video 1 (5 seconds, 2.4 MB)
2. Example Video 2 (10 seconds, 4.8 MB)
3. Example Video 3 (5 seconds, 2.1 MB)

**Styling**: `VideoDownloadInterface.css`

---

## Custom Hooks

### **useJobStatus** (`src/hooks/useJobStatus.js`)

**Purpose**: Manages job status polling and state updates.

**Usage**:
```javascript
const { status, progress, loading, error, refetch } = useJobStatus(jobId, pollingInterval);
```

**Parameters**:
- `jobId` (string): The job ID to track (null to skip polling)
- `pollingInterval` (number): Polling interval in milliseconds (default: 2000)

**Returns**:
- `status` (string): Current job status (pending, processing, completed, failed)
- `progress` (number): Progress percentage (0-100)
- `loading` (boolean): Whether status is being fetched
- `error` (string): Error message if any
- `refetch` (function): Manual refetch trigger function

**Features**:
- Automatic polling when jobId is provided
- Cleanup on unmount to prevent memory leaks
- Error handling and state management
- Manual refetch capability

---

## Service Layer

### **API Service** (`src/services/api.js`)

**Purpose**: Centralized API communication with the backend.

**Methods**:

#### Image to Video
```javascript
apiService.imageToVideo(formData, motionIntensity, duration, fps, priority)
```

#### Text to Video
```javascript
apiService.textToVideo(prompt, duration, fps, priority)
```

#### Image Generation
```javascript
apiService.generateImage(prompt, style, priority)
```

#### Get Job Status
```javascript
apiService.getJobStatus(jobId)
```

#### Download Video
```javascript
apiService.downloadVideo(videoId)
```

#### Health Check
```javascript
apiService.healthCheck()
```

**Base URL**: Configured via `REACT_APP_API_BASE_URL` environment variable (default: `http://localhost:8000/api`)

---

## Styling System

### **Color Variables** (`src/styles/App.css`)

CSS Custom Properties for consistent theming:

```css
--primary-color: #6366f1 (Indigo)
--primary-dark: #4f46e5
--primary-light: #818cf8
--secondary-color: #10b981 (Green)
--danger-color: #ef4444 (Red)
--warning-color: #f59e0b (Amber)
--text-color: #1f2937
--text-light: #6b7280
--bg-color: #f9fafb
--border-color: #e5e7eb
--success-color: #10b981
--info-color: #3b82f6
--white: #ffffff
```

### **Component-Specific Styles**

Each component has its own CSS file for scoped styles:
- `ImageToVideoForm.css`: Form styling and status display
- `TextToVideoForm.css`: Suggested prompts and form layout
- `ImageGenerationForm.css`: Style selection grid and buttons
- `JobStatusTracker.css`: Status card and form layout
- `VideoDownloadInterface.css`: Download card and instructions

### **Utility Classes** (in `App.css`)

Common utility classes for layout and spacing:
- Text alignment: `.text-center`, `.text-right`
- Colors: `.text-muted`, `.text-danger`
- Spacing: `.mt-1`, `.mt-2`, `.mt-3`, `.mb-1`, `.mb-2`, `.mb-3`
- Gaps: `.gap-1`, `.gap-2`, `.gap-3`

### **Responsive Design**

Breakpoints:
- Desktop: > 768px
- Tablet: 481px - 768px
- Mobile: < 480px

Media queries ensure proper layout on all devices.

---

## Component Data Flow

```
App (Main Router)
├── Navigation Links
├── API Health Check
└── Routes
    ├── ImageToVideoForm
    │   ├── API: imageToVideo()
    │   ├── Hook: useJobStatus()
    │   └── Display: Job Status + Progress
    ├── TextToVideoForm
    │   ├── API: textToVideo()
    │   ├── Hook: useJobStatus()
    │   └── Display: Job Status + Progress
    ├── ImageGenerationForm
    │   ├── API: generateImage()
    │   ├── Hook: useJobStatus()
    │   └── Display: Job Status + Progress
    ├── JobStatusTracker
    │   ├── Manual Search
    │   ├── API: getJobStatus()
    │   ├── Hook: useJobStatus()
    │   └── Display: Detailed Status
    └── VideoDownloadInterface
        ├── Manual Search
        └── API: downloadVideo()
```

---

## State Management Strategy

The application uses **React Hooks** for state management:

1. **Component Local State**: `useState` for form fields and UI state
2. **Side Effects**: `useEffect` for API calls and polling
3. **Custom Hooks**: `useJobStatus` for complex polling logic
4. **Service Layer**: Centralized API communication

This approach provides:
- Simplicity and predictability
- Easy testing and debugging
- Minimal dependencies
- Efficient re-renders

---

## Error Handling

All components include comprehensive error handling:

1. **API Errors**: Caught and displayed in alert messages
2. **Validation Errors**: Client-side validation before submission
3. **User Feedback**: Success/error messages with clear actions
4. **Loading States**: Disabled buttons and spinners during requests

---

## Performance Optimizations

1. **Polling Cleanup**: `useJobStatus` cleans up intervals on unmount
2. **Event Delegation**: Form submission handlers are optimized
3. **CSS Optimization**: Minimal specificity and no unused styles
4. **Code Splitting**: Components can be lazy-loaded if needed
5. **Memoization**: Consider React.memo for heavy components

---

## Accessibility Features

- Semantic HTML elements
- Proper label associations
- ARIA attributes where needed
- Keyboard navigation support
- Readable color contrasts
- Focus management

---

## Testing Considerations

For unit testing components:

```javascript
// Test example with useJobStatus mock
import { render, screen, waitFor } from '@testing-library/react';
import { useJobStatus } from '../hooks/useJobStatus';

jest.mock('../hooks/useJobStatus');

test('displays job status', async () => {
  useJobStatus.mockReturnValue({
    status: 'completed',
    progress: 100,
    loading: false,
    error: null,
    refetch: jest.fn()
  });
  
  render(<JobStatusTracker />);
  expect(screen.getByText('completed')).toBeInTheDocument();
});
```

---

## Future Enhancements

Potential improvements:
1. Add batch job submission
2. Implement job history/favorites
3. Add advanced generation parameters UI
4. Implement real-time WebSocket updates
5. Add offline support with service workers
6. Implement user authentication
7. Add dark mode support
8. Implement advanced filtering in job tracker

---

## File Structure Summary

```
frontend/src/
├── components/
│   ├── ImageToVideoForm.js (350 lines)
│   ├── ImageToVideoForm.css
│   ├── TextToVideoForm.js (300 lines)
│   ├── TextToVideoForm.css
│   ├── ImageGenerationForm.js (320 lines)
│   ├── ImageGenerationForm.css
│   ├── JobStatusTracker.js (280 lines)
│   ├── JobStatusTracker.css
│   ├── VideoDownloadInterface.js (280 lines)
│   └── VideoDownloadInterface.css
├── hooks/
│   └── useJobStatus.js (50 lines)
├── services/
│   └── api.js (120 lines)
├── styles/
│   └── App.css (500+ lines)
├── App.js (100 lines)
├── index.js (8 lines)
└── index.css (20 lines)
```

---

**Total**: ~2500+ lines of well-structured, documented React code with comprehensive CSS styling.
