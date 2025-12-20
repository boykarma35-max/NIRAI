import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any
from app.models import JobStatus
from app.config import get_logger

logger = get_logger(__name__)


class JobStore:
    """In-memory job storage with persistence support."""
    
    def __init__(self, storage_dir: Optional[Path] = None):
        self.jobs: Dict[str, Dict[str, Any]] = {}
        self.storage_dir = storage_dir
        if storage_dir:
            storage_dir.mkdir(parents=True, exist_ok=True)
    
    def create_job(self, job_type: str) -> str:
        """Create a new job and return its ID."""
        job_id = str(uuid.uuid4())
        now = datetime.utcnow().isoformat() + "Z"
        
        job_data = {
            "job_id": job_id,
            "type": job_type,
            "status": JobStatus.PENDING.value,
            "progress": 0,
            "message": "Job queued for processing",
            "result_id": None,
            "created_at": now,
            "updated_at": now
        }
        
        self.jobs[job_id] = job_data
        self._persist_job(job_id)
        logger.info(f"Created job {job_id} of type {job_type}")
        
        return job_id
    
    def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a job by ID."""
        return self.jobs.get(job_id)
    
    def update_job(self, job_id: str, **updates) -> bool:
        """Update a job's data."""
        if job_id not in self.jobs:
            logger.warning(f"Job {job_id} not found")
            return False
        
        job = self.jobs[job_id]
        job["updated_at"] = datetime.utcnow().isoformat() + "Z"
        job.update(updates)
        
        self._persist_job(job_id)
        logger.debug(f"Updated job {job_id}")
        
        return True
    
    def delete_job(self, job_id: str) -> bool:
        """Delete a job."""
        if job_id not in self.jobs:
            return False
        
        del self.jobs[job_id]
        
        if self.storage_dir:
            job_file = self.storage_dir / f"{job_id}.json"
            if job_file.exists():
                job_file.unlink()
        
        logger.info(f"Deleted job {job_id}")
        return True
    
    def _persist_job(self, job_id: str) -> None:
        """Persist a job to disk."""
        if not self.storage_dir or job_id not in self.jobs:
            return
        
        try:
            job_file = self.storage_dir / f"{job_id}.json"
            with open(job_file, "w") as f:
                json.dump(self.jobs[job_id], f, indent=2)
        except Exception as e:
            logger.error(f"Failed to persist job {job_id}: {e}")
    
    def load_persisted_jobs(self) -> None:
        """Load persisted jobs from disk."""
        if not self.storage_dir or not self.storage_dir.exists():
            return
        
        try:
            for job_file in self.storage_dir.glob("*.json"):
                with open(job_file, "r") as f:
                    job_data = json.load(f)
                    self.jobs[job_data["job_id"]] = job_data
            
            logger.info(f"Loaded {len(self.jobs)} persisted jobs")
        except Exception as e:
            logger.error(f"Failed to load persisted jobs: {e}")


class FileStore:
    """Manage file uploads and storage."""
    
    def __init__(self, upload_dir: Path, allowed_extensions: list[str]):
        self.upload_dir = upload_dir
        self.allowed_extensions = set(allowed_extensions)
        upload_dir.mkdir(parents=True, exist_ok=True)
    
    def is_allowed_file(self, filename: str) -> bool:
        """Check if file extension is allowed."""
        if "." not in filename:
            return False
        ext = filename.rsplit(".", 1)[1].lower()
        return ext in self.allowed_extensions
    
    def save_file(self, file_data: bytes, original_filename: str) -> Optional[str]:
        """Save uploaded file and return its ID."""
        if not self.is_allowed_file(original_filename):
            logger.warning(f"File {original_filename} has disallowed extension")
            return None
        
        file_id = str(uuid.uuid4())
        _, ext = original_filename.rsplit(".", 1)
        filename = f"{file_id}.{ext}"
        
        try:
            filepath = self.upload_dir / filename
            with open(filepath, "wb") as f:
                f.write(file_data)
            
            logger.info(f"Saved file {filename}")
            return file_id
        except Exception as e:
            logger.error(f"Failed to save file: {e}")
            return None
    
    def get_file_path(self, file_id: str) -> Optional[Path]:
        """Get the path for a file ID."""
        for filepath in self.upload_dir.glob(f"{file_id}.*"):
            return filepath
        return None
    
    def delete_file(self, file_id: str) -> bool:
        """Delete a file by ID."""
        filepath = self.get_file_path(file_id)
        if filepath:
            try:
                filepath.unlink()
                logger.info(f"Deleted file {file_id}")
                return True
            except Exception as e:
                logger.error(f"Failed to delete file {file_id}: {e}")
        return False
