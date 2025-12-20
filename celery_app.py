#!/usr/bin/env python3
"""
Celery Worker Management Script

This script provides a convenient way to start the Celery worker and beat scheduler
for the NIRAI Video Generation API.
"""

import os
import sys
import argparse
from pathlib import Path

# Add the project root to the Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def start_worker(concurrency=4, loglevel="INFO", beat=False):
    """Start the Celery worker."""
    from app.worker import app as celery_app
    from app.config import settings
    
    # Celery command arguments
    argv = [
        "celery",
        "worker",
        "-A", "app.worker",
        "--loglevel", loglevel,
        "--concurrency", str(concurrency),
        "--pool", "prefork",
        "--max-tasks-per-child", "100",
        "--time-limit", str(settings.job_timeout),
        "--soft-time-limit", str(int(settings.job_timeout * 0.9))
    ]
    
    if beat:
        argv.extend(["-B", "--schedule", "celerybeat-schedule.db"])
    
    try:
        celery_app.worker_main(argv)
    except KeyboardInterrupt:
        print("\nShutting down Celery worker...")
        sys.exit(0)

def start_beat(loglevel="INFO"):
    """Start the Celery beat scheduler."""
    from app.worker import app as celery_app
    
    # Celery beat command arguments
    argv = [
        "celery",
        "beat",
        "-A", "app.worker",
        "--loglevel", loglevel,
        "--max-interval", "300"
    ]
    
    try:
        celery_app.start(argv)
    except KeyboardInterrupt:
        print("\nShutting down Celery beat...")
        sys.exit(0)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Celery Worker Management for NIRAI API")
    parser.add_argument("command", choices=["worker", "beat", "both"],
                       help="Command to execute: worker, beat, or both")
    parser.add_argument("--concurrency", "-c", type=int, default=4,
                       help="Number of concurrent worker processes (default: 4)")
    parser.add_argument("--loglevel", "-l", default="INFO",
                       help="Logging level (default: INFO)")
    
    args = parser.parse_args()
    
    if args.command == "worker":
        start_worker(concurrency=args.concurrency, loglevel=args.loglevel)
    elif args.command == "beat":
        start_beat(loglevel=args.loglevel)
    elif args.command == "both":
        # This would typically require multiprocessing or separate terminals
        print("To run both worker and beat:")
        print("1. Terminal 1: python celery_app.py worker")
        print("2. Terminal 2: python celery_app.py beat")
        sys.exit(1)