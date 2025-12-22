# NIRAI Video Generation API

A FastAPI-based backend service for generating videos from images and text prompts.

## Features

- **Image to Video**: Convert static images into dynamic videos with motion effects
- **Text to Video**: Generate videos directly from text descriptions
- **Image Generation**: Create images from text prompts
- **Job Status Tracking**: Monitor the progress of generation tasks
- **Video Download**: Download generated videos
- **RESTful API**: Well-structured, documented API endpoints
- **Input Validation**: Comprehensive validation for all requests
- **Error Handling**: Robust error handling with meaningful error messages
- **CORS Support**: Configured for frontend communication
- **Logging & Monitoring**: Detailed logging for debugging and monitoring
- **Interactive API Documentation**: Swagger UI and ReDoc available

## Tech Stack

- **Framework**: FastAPI
- **Server**: Uvicorn
- **Validation**: Pydantic
- **Configuration**: Pydantic Settings

## Setup

### Prerequisites

- Python 3.9+
- pip

### Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd nirai
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Configure environment variables:
```bash
cp .env.example .env
```

Edit `.env` with your configuration:
```env
ENVIRONMENT=development
DEBUG=true
LOG_LEVEL=INFO

# Database
DATABASE_URL=sqlite:///./nirai.db
AUTO_CREATE_DB=true

# Uploads
MAX_UPLOAD_SIZE=104857600
ALLOWED_EXTENSIONS=jpg,jpeg,png,gif

# Frontend
FRONTEND_URL=http://localhost:3000
```

## Database Migrations (Alembic)

Apply the latest schema:

```bash
alembic upgrade head
```

Generate a new migration (after editing SQLAlchemy models):

```bash
alembic revision --autogenerate -m "describe change"
```

## Running the Server

### Development

```bash
python main.py
```

The API will be available at `http://localhost:8000`

### Production

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

## API Documentation

### Interactive Documentation

- **Swagger UI**: http://localhost:8000/api/docs
- **ReDoc**: http://localhost:8000/api/redoc

### Endpoints

#### Image to Video
```
POST /api/image-to-video
Content-Type: multipart/form-data

Parameters:
- file: Image file (required)
- motion_intensity: float (0.0-1.0, default: 0.5)
- duration: int (1-60 seconds, default: 5)
- fps: int (1-60, default: 24)

Response:
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "pending",
  "message": "Image to video conversion queued for processing"
}
```

#### Text to Video
```
POST /api/text-to-video
Content-Type: application/json

Body:
{
  "prompt": "A beautiful sunset over mountains",
  "duration": 10,
  "fps": 24,
  "style": "cinematic"
}

Response:
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "pending",
  "message": "Text to video generation queued for processing"
}
```

#### Image Generation
```
POST /api/image-generation
Content-Type: application/json

Body:
{
  "prompt": "A majestic lion in the savanna",
  "style": "realistic"
}

Response:
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "pending",
  "message": "Image generation queued for processing"
}
```

#### Get Job Status
```
GET /api/job-status/{job_id}

Response:
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "processing",
  "progress": 45,
  "message": "Processing video...",
  "result_id": null,
  "created_at": "2024-01-01T10:00:00Z",
  "updated_at": "2024-01-01T10:01:00Z"
}
```

#### Download Video
```
GET /api/download/{video_id}

Returns: Binary video file (MP4)
```

#### Health Check
```
GET /api/health

Response:
{
  "status": "healthy",
  "environment": "development",
  "version": "0.1.0"
}
```

## Project Structure

```
nirai/
├── app/
│   ├── __init__.py
│   ├── main.py           # Application entry point
│   ├── config.py         # Configuration and settings
│   ├── models.py         # Pydantic models for request/response
│   ├── routes.py         # API endpoint definitions
│   └── storage.py        # Job and file storage management
├── uploads/              # User uploaded files
├── videos/               # Generated videos
├── temp/                 # Temporary files
├── logs/                 # Job data and logs
├── main.py               # Application runner
├── requirements.txt      # Python dependencies
├── setup.py              # Package setup
├── .env.example          # Example environment variables
├── .gitignore            # Git ignore rules
└── README.md             # This file
```

## Error Handling

The API returns meaningful error responses:

```json
{
  "error": "ValidationError",
  "message": "Invalid request parameters",
  "detail": "Motion intensity must be between 0 and 1"
}
```

### Common Status Codes

- `200 OK`: Successful request
- `400 Bad Request`: Invalid parameters or file format
- `404 Not Found`: Resource not found
- `413 Payload Too Large`: File exceeds maximum size
- `500 Internal Server Error`: Server error

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| ENVIRONMENT | deployment environment | development |
| DEBUG | enable debug mode | true |
| LOG_LEVEL | logging level | INFO |
| MAX_UPLOAD_SIZE | max file upload size (bytes) | 104857600 (100MB) |
| ALLOWED_EXTENSIONS | comma-separated file extensions | jpg,jpeg,png,gif |
| FRONTEND_URL | frontend URL for CORS | http://localhost:3000 |

## Logging

The application uses Python's standard logging module. Logs are output to stdout with the following format:

```
TIMESTAMP - LOGGER_NAME - LEVEL - MESSAGE
```

### Log Levels

- `DEBUG`: Detailed information for debugging
- `INFO`: General informational messages
- `WARNING`: Warning messages
- `ERROR`: Error messages
- `CRITICAL`: Critical error messages

## Development

### Adding New Endpoints

1. Define request/response models in `app/models.py`
2. Add the endpoint function in `app/routes.py`
3. Include comprehensive docstrings
4. Add validation logic

### Testing

```bash
# Run tests (when available)
pytest
```

## Performance Considerations

- Maximum file upload: 100MB (configurable)
- Supported image formats: JPG, JPEG, PNG, GIF
- Video duration: 1-60 seconds
- Frame rates: 1-60 FPS

## Future Enhancements

- WebSocket support for real-time progress updates
- Batch processing API
- Advanced video editing options
- Multiple AI model backends
- Caching layer for frequently generated content
- Rate limiting and authentication
- Database persistence for jobs

## License

MIT License

## Contributing

Contributions are welcome! Please follow these guidelines:

1. Create a feature branch
2. Write clear commit messages
3. Add tests for new features
4. Ensure code quality with linting
5. Submit a pull request

## Support

For issues and questions, please open an issue in the repository.
