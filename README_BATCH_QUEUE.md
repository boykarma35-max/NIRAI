# Batch Processing and Job Queue System

## Overview

This implementation adds a comprehensive batch processing and job queue system to the NIRAI Video Generation Platform. The system provides reliable, scalable video generation with support for concurrent processing, priority queues, retry logic, webhook notifications, and batch operations.

## Architecture

### Core Components

1. **Database Layer (SQLAlchemy)**
   - PostgreSQL/SQLite support
   - Persistent storage for jobs and metadata
   - ACID compliance for reliability
   - Foreign key relationships for data integrity

2. **Job Queue System (Celery + Redis)**
   - Distributed task queue
   - Priority-based job processing
   - Automatic retry mechanisms
   - Timeout handling
   - Concurrent worker processes

3. **API Layer (FastAPI)**
   - RESTful endpoints for job management
   - Real-time status tracking
   - Batch job submission
   - Webhook integration
   - Queue statistics

4. **Worker Layer**
   - Celery tasks for video processing
   - Simulated AI/ML pipeline (replaceable with real models)
   - Progress tracking
   - Error handling and recovery
   - Webhook notifications

5. **Monitoring Layer**
   - Queue statistics endpoint
   - Health checks
   - Job status tracking
   - Failure detection and cleanup
   - Performance metrics

## Features Implemented

### 1. Job Queue Management

- **Priority Queues**: Four priority levels (CRITICAL, HIGH, MEDIUM, LOW)
- **Concurrent Processing**: Multiple workers process jobs simultaneously
- **Persistent Storage**: Jobs survive application restarts
- **Status Tracking**: Real-time job progress monitoring
- **Timeout Protection**: Configurable job timeouts to prevent hangs
- **Dead Job Cleanup**: Automatic cleanup of old failed jobs

### 2. Job Types

- **Image to Video Conversion**: Convert static images into animated videos
- **Text to Video Generation**: Generate videos from text prompts
- **Image Generation**: Create images from text descriptions
- **Batch Processing**: Submit multiple jobs in a single request

### 3. Retry and Error Handling

- **Automatic Retries**: Configurable retry attempts with exponential backoff
- **Failure Tracking**: Detailed error messages and failure counts
- **Retry Limits**: Prevents infinite retry loops
- **Graceful Degradation**: System continues operating even when individual jobs fail

### 4. Webhook Notifications

- **Real-time Updates**: Immediate status notifications via HTTP webhooks
- **Job Progress**: Progress percentage and status changes
- **Secure Signatures**: HMAC-SHA256 signatures for webhook verification
- **Customizable**: Webhook URL and secret per job or batch

### 5. Batch Processing

- **Bulk Submission**: Submit multiple videos in one API call
- **Batch Tracking**: Track entire batch status and progress
- **Individual Job Status**: Monitor each job within a batch
- **Batch Webhooks**: Webhook notifications for batch status updates

### 6. Queue Statistics

- **Queue Lengths**: View counts by job status (pending, processing, completed, failed)
- **Priority Distribution**: See queue breakdown by priority level
- **Wait Times**: Calculate average wait time for pending jobs
- **Processing Metrics**: Track system throughput and performance

## Installation

### Prerequisites

```bash
# Install Redis (for job queue)
# macOS
brew install redis

# Ubuntu/Debian
sudo apt-get install redis-server

# Or use Docker
docker run -d -p 6379:6379 redis:alpine
```

### Install Dependencies

```bash
cd /path/to/project
pip install -r requirements.txt
```

### Database Setup

The system automatically creates database tables on first run. For production, configure your database URL:

```bash
# SQLite (default, development)
export DATABASE_URL="sqlite:///./nirai.db"

# PostgreSQL (production)
export DATABASE_URL="postgresql://user:password@localhost/nirai_db"
```

### Configuration

Create a `.env` file or set environment variables:

```bash
# Redis Configuration
REDIS_URL=redis://localhost:6379

# Database Configuration
DATABASE_URL=sqlite:///./nirai.db

# Worker Configuration
MAX_WORKERS=4
JOB_TIMEOUT=3600
MAX_RETRIES=3

# File Storage
touch .env
```

## Usage

### Starting the System

1. **Start Redis** (if using external Redis):
```bash
redis-server
```

2. **Start Celery Worker**:
```bash
# Method 1: Using the management script
python celery_app.py worker -c 4 -l INFO

# Method 2: Direct Celery command
celery -A app.worker worker --loglevel=INFO --concurrency=4 --pool prefork

# With beat scheduler (for periodic tasks)
python celery_app.py worker --beat -c 4 -l INFO
```

3. **Start Celery Beat** (separate terminal, for periodic tasks):
```bash
# Method 1: Using the management script
python celery_app.py beat -l INFO

# Method 2: Direct Celery command
celery -A app.worker beat --loglevel=INFO --max-interval 300
```

4. **Start FastAPI Application**:
```bash
# Development mode
python main.py

# Or with uvicorn
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### API Endpoints

#### 1. Submit Image-to-Video Job

```bash
curl -X POST "http://localhost:8000/api/image-to-video" \
  -F "file=@/path/to/image.jpg" \
  -F "motion_intensity=0.5" \
  -F "duration=10" \
  -F "fps=24" \
  -F "priority=high"
```

**Response:**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "pending",
  "message": "Image to video conversion queued for processing",
  "priority": "high",
  "estimated_time": 300
}
```

#### 2. Submit Text-to-Video Job

```bash
curl -X POST "http://localhost:8000/api/text-to-video" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "A beautiful sunset over mountains",
    "duration": 10,
    "fps": 24,
    "style": "cinematic",
    "priority": "medium",
    "webhook_url": "https://your-app.com/webhook",
    "webhook_secret": "your-secret"
  }'
```

**Response:**
```json
{
  "job_id": "660e8400-e29b-41d4-a716-446655440001",
  "status": "pending",
  "message": "Text to video generation queued for processing",
  "priority": "medium",
  "estimated_time": 300
}
```

#### 3. Submit Batch Job

```bash
curl -X POST "http://localhost:8000/api/batch-jobs" \
  -H "Content-Type: application/json" \
  -d '{
    "jobs": [
      {
        "type": "text_to_video",
        "prompt": "Sunset over mountains",
        "duration": 10,
        "priority": "high"
      },
      {
        "type": "image_generation",
        "prompt": "Beautiful landscape",
        "priority": "medium"
      }
    ],
    "priority": "high",
    "webhook_url": "https://your-app.com/webhook"
  }'
```

**Response:**
```json
{
  "job_id": "batch-770e8400-e29b-41d4-a716-446655440002",
  "status": "pending",
  "message": "Batch job queued with 5 individual jobs",
  "priority": "high",
  "batch_id": "batch-770e8400-e29b-41d4-a716-446655440002",
  "estimated_time": 1500
}
```

#### 4. Check Job Status

```bash
curl "http://localhost:8000/api/job-status/{job_id}"
```

**Response:**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "processing",
  "progress": 75,
  "message": "Converting image to video...",
  "result_id": null,
  "created_at": "2024-01-01T10:00:00Z",
  "updated_at": "2024-01-01T10:02:00Z",
  "priority": "high",
  "retry_count": 0,
  "error_message": null,
  "webhook_url": "https://your-app.com/webhook"
}
```

#### 5. Check Batch Status

```bash
curl "http://localhost:8000/api/batch-status/{batch_id}"
```

**Response:**
```json
{
  "batch_id": "batch-770e8400-e29b-41d4-a716-446655440002",
  "status": "processing",
  "job_count": 5,
  "completed_count": 2,
  "failed_count": 0,
  "progress": 40,
  "jobs": [
    {
      "job_id": "job-880e8400-e29b-41d4-a716-446655440003",
      "status": "completed",
      "progress": 100,
      "message": "Video generation completed successfully",
      "created_at": "2024-01-01T10:00:00Z",
      "updated_at": "2024-01-01T10:05:00Z"
    }
    // ... more jobs
  ],
  "created_at": "2024-01-01T10:00:00Z",
  "updated_at": "2024-01-01T10:05:00Z"
}
```

#### 6. Get Queue Statistics

```bash
curl "http://localhost:8000/api/queue-stats"
```

**Response:**
```json
{
  "total_pending": 42,
  "total_processing": 8,
  "total_completed": 156,
  "total_failed": 3,
  "average_wait_time": 45.2,
  "queue_length_by_priority": {
    "critical": 2,
    "high": 10,
    "medium": 20,
    "low": 10
  }
}
```

#### 7. Health Check

```bash
curl "http://localhost:8000/api/health"
```

**Response:**
```json
{
  "status": "healthy",
  "environment": "development",
  "version": "0.1.0",
  "queue_system": "operational",
  "database": "connected"
}
```

### Webhook Integration

#### Webhook Payload Example

When a job status changes, the system sends a POST request to the configured webhook URL:

```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "completed",
  "progress": 100,
  "message": "Video generation completed successfully",
  "result_id": "video-12345.mp4",
  "created_at": "2024-01-01T10:00:00Z",
  "updated_at": "2024-01-01T10:05:00Z",
  "webhook_secret": "your-secret"
}
```

#### Webhook Signature Verification

Webhooks include a signature for security verification:

```python
import hmac
import hashlib

def verify_webhook_signature(payload, signature, secret):
    expected_signature = hmac.new(
        secret.encode(),
        payload.encode(),
        hashlib.sha256
    ).hexdigest()
    
    return hmac.compare_digest(f"sha256={expected_signature}", signature)

# Usage
signature = request.headers.get('X-Webhook-Signature')
if verify_webhook_signature(payload, signature, webhook_secret):
    # Process webhook
    pass
```

### Python SDK Example

```python
import requests
from typing import Dict, Optional

class NiraiClient:
    def __init__(self, base_url: str = "http://localhost:8000/api"):
        self.base_url = base_url
    
    def image_to_video(self, image_path: str, **kwargs) -> Dict:
        with open(image_path, 'rb') as f:
            files = {'file': f}
            data = kwargs
            response = requests.post(f"{self.base_url}/image-to-video", files=files, data=data)
        return response.json()
    
    def text_to_video(self, prompt: str, **kwargs) -> Dict:
        payload = {"prompt": prompt, **kwargs}
        response = requests.post(f"{self.base_url}/text-to-video", json=payload)
        return response.json()
    
    def get_job_status(self, job_id: str) -> Dict:
        response = requests.get(f"{self.base_url}/job-status/{job_id}")
        return response.json()
    
    def get_batch_status(self, batch_id: str) -> Dict:
        response = requests.get(f"{self.base_url}/batch-status/{batch_id}")
        return response.json()
    
    def get_queue_stats(self) -> Dict:
        response = requests.get(f"{self.base_url}/queue-stats")
        return response.json()

# Usage
client = NiraiClient()

# Submit job
job = client.text_to_video(
    prompt="A beautiful landscape",
    duration=10,
    priority="high",
    webhook_url="https://your-app.com/webhook"
)

# Check status
status = client.get_job_status(job['job_id'])
print(f"Job status: {status['status']}, Progress: {status['progress']}%")
```

## Configuration Options

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `sqlite:///./nirai.db` | Database connection string |
| `REDIS_URL` | `redis://localhost:6379` | Redis server URL |
| `MAX_WORKERS` | `4` | Number of Celery worker processes |
| `JOB_TIMEOUT` | `3600` | Maximum job processing time (seconds) |
| `MAX_RETRIES` | `3` | Maximum retry attempts per job |
| `WEBHOOK_TIMEOUT` | `30` | Webhook request timeout (seconds) |
| `MAX_UPLOAD_SIZE` | `104857600` | Maximum file upload size (bytes) |
| `LOG_LEVEL` | `INFO` | Logging level (DEBUG, INFO, WARNING, ERROR) |

### Celery Configuration

The Celery configuration in `app/worker.py` includes:

- **Task Time Limits**: 1 hour maximum per task
- **Retry Logic**: 3 attempts with exponential backoff
- **Prefetch Configuration**: 1 task per worker (fair distribution)
- **Result Expiration**: 1 hour result storage
- **Worker Lifecycle**: 100 tasks per worker process
- **Periodic Tasks**: Failed task cleanup and stuck job retry

### Database Configuration

The system uses SQLAlchemy with these settings:

- **Connection Pooling**: Automatic database connection management
- **Transaction Management**: ACID compliant operations
- **Migration Ready**:Alembic migrations can be added
- **Index Optimization**: Indexed queries for common operations

## Monitoring and Maintenance

### Log Files

Logs are stored in different locations:

- **Application logs**: `logs/app.log`
- **Celery worker logs**: `logs/celery/worker.log`
- **Celery beat logs**: `logs/celery/beat.log`
- **Error logs**: Automatic rotation and archival

### Monitoring Queue Health

```bash
# Check Redis connectivity
redis-cli ping

# Check Celery worker status
celery -A app.worker status

# View Celery queue length
celery -A app.worker inspect active

# Monitor queue statistics
curl http://localhost:8000/api/queue-stats
```

### Database Maintenance

```bash
# Backup database (SQLite)
cp nirai.db nirai.db.backup

# Check for failed jobs
sqlite3 nirai.db "SELECT * FROM video_generation_jobs WHERE status = 'failed'"

# Clean up old completed jobs (run manually)
"""
This would be done through the cleanup_failed_tasks periodic task
"""
```

### Scaling Considerations

1. **Horizontal Scaling**: Run multiple Celery workers on different servers connected to the same Redis
2. **Database Scaling**: Use PostgreSQL with connection pooling for production
3. **Redis Scaling**: Use Redis Sentinel for high availability
4. **Load Balancing**: Use a reverse proxy like Nginx for API load balancing
5. **Cloud Deployment**: Ready for AWS, GCP, Azure with managed Redis and PostgreSQL

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                    API Layer (FastAPI)                        │
│  ┌─────────────┐  ┌─────────────┐  ┌────────────────┐       │
│  │  Submit Job │  │Check Status │  │ Batch Submit   │       │
│  └──────┬──────┘  └──────┬──────┘  └────────┬──────┘       │
└─────────┼────────────────┼───────────────────┼──────────────┘
          │                │                   │
┌─────────┼────────────────┼───────────────────┼──────────────┐
│         ▼                ▼                   ▼              │
│   ┌──────────────────────────────────────────────────┐        │
│   │           Database Layer (SQLAlchemy)          │        │
│   │  ┌──────────────────┐  ┌──────────────────┐   │        │
│   │  │  Video Jobs      │  │  Batch Jobs      │   │        │
│   │  │  - Status        │  │  - Batch Status  │   │        │
│   │  │  - Priority      │  │  - Job Count   │   │        │
│   │  │  - Retry Logic   │  │  - Progress    │   │        │
│   │  └──────────────────┘  └──────────────────┘   │        │
│   └──────────────────────────────────────────────────┘        │
└───────────────────────────────────────────────────────────────┘
                           │
┌──────────────────────────┼──────────────────────────────────────┐
│        Redis Queue       │                                      │
│   ┌─────────────────┐    │                                      │
│   │  Celery Tasks   │◄───┼─────────────────────────────────────►│
│   │  - Priority     │    │           Worker Layer               │
│   │    Queueing     │    │  ┌────────────────────────────┐    │
│   └─────────────────┘    │  │ Worker Processes (4x)      │    │
└──────────────────────────┘  │  │  - Simulated AI/ML        │    │
                              │  │  - Progress Tracking      │    │
                              │  │  - Error Recovery         │    │
                              │  └────────────────────────────┘    │
                              └──────────────────────────────────────┘
                                         │
                               ┌─────────┴───────────┐
                               ▼                     ▼
                      ┌────────────────┐  ┌──────────────────┐
                      │  Webhook API   │  │  File Storage    │
                      │  Notifications │  │  (Uploads/Videos)│
                      └────────────────┘  └──────────────────┘
```

## Testing

### Test the setup

```bash
# Test health check
curl http://localhost:8000/api/health

# Test queue statistics
curl http://localhost:8000/api/queue-stats

# Submit a test job
curl -X POST http://localhost:8000/api/text-to-video \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Test video generation"}'

# Check worker logs
# (In separate terminal with Celery worker running)
```

### Load Testing

```bash
# Install locust
pip install locust

# Create a locust file (load_test.py)
"""
from locust import HttpUser, task, between

class NiraiUser(HttpUser):
    wait_time = between(1, 3)
    
    @task(3)
    def submit_text_to_video(self):
        self.client.post("/api/text-to-video", json={
            "prompt": "A beautiful sunset over mountains",
            "duration": 10,
            "priority": "medium"
        })
    
    @task(1)
    def check_queue_stats(self):
        self.client.get("/api/queue-stats")
"""

# Run load test
locust -f load_test.py --host=http://localhost:8000
# Open http://localhost:8089 in browser
```

## Transition Guide from Old System

### Key Changes

1. **Storage Backend**: Now uses SQLAlchemy database instead of in-memory storage
2. **Queue System**: Replaced simple file-based queue with Celery + Redis
3. **Job Models**: Enhanced with priority, retry logic, and webhook support
4. **API Response Format**: Added estimated_time, priority, and batch_id fields
5. **Status Tracking**: More detailed progress and error information
6. **Batch Operations**: New batch submission and tracking endpoints

### Migration Steps

1. **Update dependencies**:
```bash
pip install -r requirements.txt  # New dependencies added
```

2. **Configure environment**:
```bash
# Add to .env
DATABASE_URL=sqlite:///./nirai.db
REDIS_URL=redis://localhost:6379
```

3. **Initialize database**:
```bash
# Database tables are auto-created on first run
python -c "from app.database import create_tables; create_tables()"
```

4. **Start services**:
```bash
# Start Redis (if using external)
redis-server

# Start Celery worker
python celery_app.py worker -c 4

# Start API
python main.py
```

5. **Update API clients**:
   - New response format includes `priority`, `estimated_time`, `batch_id`
   - New endpoints for batch operations
   - Webhook support for real-time updates

### Backward Compatibility

The system maintains compatibility with existing endpoints:
- `/api/image-to-video` - Still works with enhanced features
- `/api/text-to-video` - Enhanced with priority and webhook support
- `/api/image-generation` - Enhanced with queue integration
- `/api/job-status/{job_id}` - Enhanced response format
- `/api/download/{video_id}` - Unchanged functionality
- `/api/health` - Enhanced with queue system status

## Troubleshooting

### Common Issues

1. **Redis Connection Error**
   - Solution: Start Redis server or check REDIS_URL configuration

2. **Database Connection Error**
   - Solution: Check DATABASE_URL and ensure database server is running

3. **Celery Worker Not Processing Jobs**
   - Solution: Check worker logs, verify Redis connectivity, restart worker

4. **Stuck Jobs in "pending" Status**
   - Solution: Check if workers are running, verify queue length, restart if needed

5. **Webhook Delivery Failures**
   - Solution: Check webhook URLs, verify network connectivity, check timeout settings

### Debug Commands

```bash
# Check Celery worker status
celery -A app.worker status

# Inspect Celery queue
celery -A app.worker inspect active

# Check Redis queue length
redis-cli LLEN celery

# Monitor Celery logs
tail -f logs/celery/worker.log

# Test database connection
python -c "from app.database import get_db; list(get_db())"
```

## Future Enhancements

### Planned Features

1. **Real-time WebSocket Updates**: WebSocket endpoint for live progress updates
2. **Advanced Analytics**: Detailed processing metrics and performance dashboards
3. **Machine Learning Integration**: Real AI/ML models for video generation
4. **GPU Acceleration**: CUDA support for faster video processing
5. **Cloud Storage Integration**: AWS S3, Google Cloud Storage, Azure Blob
6. **Advanced Scheduling**: Cron-style job scheduling
7. **Multi-language Support**: Video generation with different language prompts
8. **Video Templates**: Pre-defined templates for common video types
9. **Collaborative Features**: Team accounts and shared workspaces
10. **Video Editing API**: Post-processing and video editing capabilities

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Run the test suite
6. Submit a pull request

## License

This project is part of the NIRAI Video Generation Platform.

## Support

For issues and questions:
- GitHub Issues: [Create an issue](https://github.com/your-repo/issues)
- Documentation: [Full API Documentation](http://localhost:8000/api/docs)
- Email: support@nirai.io