# NIRAI Video Generation Platform - Startup Guide

## Overview

The NIRAI Video Generation Platform consists of:
- **Backend**: FastAPI server for video and image generation (runs on port 8000)
- **Frontend**: React web application (runs on port 3000)

## Prerequisites

- Python 3.9+ (for backend)
- Node.js 14+ and npm (for frontend)
- Git

## Project Structure

```
nirai/
├── app/                    # Backend FastAPI application
│   ├── __init__.py
│   ├── config.py
│   ├── database.py
│   ├── main.py
│   ├── models.py
│   ├── routes.py
│   ├── storage.py
│   └── worker.py
├── frontend/               # React frontend application
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   ├── hooks/
│   │   ├── services/
│   │   ├── styles/
│   │   ├── App.js
│   │   ├── index.js
│   │   └── index.css
│   ├── package.json
│   ├── .env
│   └── README.md
├── celery_app.py
├── main.py
├── requirements.txt
├── .env.example
├── README.md
└── STARTUP.md (this file)
```

## Backend Setup

### 1. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment Variables

Copy the example environment file and configure it:

```bash
cp .env.example .env
```

Edit `.env` and set:
```env
# API Configuration
API_TITLE=NIRAI Video Generation API
API_DESCRIPTION=Generate videos and images using AI
API_VERSION=1.0.0
API_PREFIX=/api

# Environment
ENVIRONMENT=development
DEBUG=true

# Server Configuration
HOST=0.0.0.0
PORT=8000

# Frontend URL for CORS
FRONTEND_URL=http://localhost:3000

# File Configuration
MAX_UPLOAD_SIZE=104857600  # 100MB
ALLOWED_EXTENSIONS=jpg,jpeg,png,gif

# Logging
LOG_LEVEL=INFO
LOG_FORMAT=json

# Celery Configuration (if using task queue)
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
```

### 3. Initialize Database (if needed)

```bash
python -c "from app.database import create_tables; create_tables()"
```

### 4. Start Backend Server

For development:
```bash
python main.py
```

The backend API will be available at: `http://localhost:8000`

API Documentation:
- Swagger UI: `http://localhost:8000/api/docs`
- ReDoc: `http://localhost:8000/api/redoc`

## Frontend Setup

### 1. Install Dependencies

```bash
cd frontend
npm install
```

### 2. Configure Environment Variables

The frontend uses the following environment file (already configured):

```bash
# .env file is already created with default values
# REACT_APP_API_BASE_URL=http://localhost:8000/api
```

If you need to change the API base URL, edit `frontend/.env`:

```env
REACT_APP_API_BASE_URL=http://localhost:8000/api
```

### 3. Start Development Server

```bash
npm start
```

The frontend will be available at: `http://localhost:3000`

## Complete Startup (Both Backend and Frontend)

### Terminal 1: Backend
```bash
# From project root
python main.py
# Output: Starting NIRAI API Server on http://0.0.0.0:8000
```

### Terminal 2: Frontend
```bash
# From project root
cd frontend
npm start
# Output: Compiled successfully! App is running at http://localhost:3000
```

## API Endpoints

The backend exposes the following endpoints:

### Video Generation
- `POST /api/image-to-video` - Convert image to video
- `POST /api/text-to-video` - Generate video from text
- `POST /api/image-generation` - Generate image from text

### Job Management
- `GET /api/job-status/{job_id}` - Check job status
- `GET /api/download/{video_id}` - Download generated content

### System
- `GET /api/health` - Health check
- `GET /api/docs` - Swagger documentation
- `GET /api/redoc` - ReDoc documentation

## Frontend Routes

The frontend provides the following routes:

- `/` - Image to Video Generation
- `/text-to-video` - Text to Video Generation
- `/image-generation` - Image Generation
- `/job-status` - Job Status Tracker
- `/download` - Download Generated Content

## Development Workflow

### 1. Making Backend Changes
- Edit files in `app/` directory
- Server will auto-reload if DEBUG=true
- Check the backend terminal for error logs

### 2. Making Frontend Changes
- Edit files in `frontend/src/` directory
- Browser will auto-refresh on file save
- Check the frontend terminal for build errors
- Use React DevTools browser extension for debugging

### 3. Testing API Changes
- Use Swagger UI at `http://localhost:8000/api/docs`
- Or use curl/Postman to test endpoints
- Frontend must be running to see API health status

## Troubleshooting

### Backend Won't Start
```
Error: Address already in use
Solution: Change PORT in .env or kill the process using port 8000
```

### Frontend Won't Start
```
npm ERR! EACCES: permission denied
Solution: Run 'npm cache clean --force' and try again
```

### API Connection Error
```
Error: Unable to connect to backend API
Solutions:
1. Ensure backend is running on http://localhost:8000
2. Check REACT_APP_API_BASE_URL in frontend/.env
3. Verify CORS configuration in backend
```

### File Upload Fails
```
Error: File too large
Solution: Increase MAX_UPLOAD_SIZE in .env (default: 100MB)
```

### Job Status Not Updating
```
Solution:
1. Check that backend is running
2. Verify job ID is correct
3. Check browser console for API errors
4. Ensure polling interval is set correctly
```

## Production Deployment

### Backend
```bash
# Production build
pip install -r requirements.txt
export ENVIRONMENT=production
export DEBUG=false
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

### Frontend
```bash
# Production build
cd frontend
npm run build
# Serves static files from frontend/build directory
# Deploy to static hosting or CDN
```

## Performance Optimization

### Backend
- Use gunicorn/uvicorn with multiple workers
- Enable caching for frequently accessed endpoints
- Use async operations where possible
- Monitor resource usage (CPU, memory)

### Frontend
- Enable code splitting and lazy loading
- Optimize images and assets
- Use production build (`npm run build`)
- Enable gzip compression on server
- Use CDN for static assets

## Logging and Monitoring

### Backend Logs
- Check logs in the terminal where backend is running
- Log level can be configured with LOG_LEVEL in .env
- Logs are output to console and file (if configured)

### Frontend Logs
- Check browser console for errors
- Check Network tab in DevTools for API requests
- Check terminal where npm start is running for build errors

## Additional Resources

- Backend README: See `README.md` for backend details
- Frontend README: See `frontend/README.md` for frontend details
- API Documentation: `http://localhost:8000/api/docs`
- React Documentation: https://react.dev
- FastAPI Documentation: https://fastapi.tiangolo.com

## Support and Questions

For issues and questions:
1. Check the troubleshooting section above
2. Review the relevant README files
3. Check API documentation at `/api/docs`
4. Review error logs in backend and frontend terminals
5. Use browser DevTools for frontend debugging

---

**Happy generating! 🎬🎨**
