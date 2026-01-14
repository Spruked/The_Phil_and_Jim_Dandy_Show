from fastapi import FastAPI, BackgroundTasks, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import time
import asyncio
from pathlib import Path
import json
import subprocess
import os
import random

# WebSocket connection manager for live updates
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, List[WebSocket]] = {}  # episode_id -> list of websockets

    async def connect(self, websocket: WebSocket, episode_id: str):
        await websocket.accept()
        if episode_id not in self.active_connections:
            self.active_connections[episode_id] = []
        self.active_connections[episode_id].append(websocket)

    def disconnect(self, websocket: WebSocket, episode_id: str):
        if episode_id in self.active_connections:
            if websocket in self.active_connections[episode_id]:
                self.active_connections[episode_id].remove(websocket)
            if not self.active_connections[episode_id]:
                del self.active_connections[episode_id]

    async def broadcast_to_episode(self, episode_id: str, message: Dict[str, Any]):
        if episode_id in self.active_connections:
            for websocket in self.active_connections[episode_id]:
                try:
                    await websocket.send_json(message)
                except:
                    # Remove dead connections
                    self.disconnect(websocket, episode_id)

manager = ConnectionManager()

app = FastAPI(
    title="Dandy Show Master API",
    description="FastAPI backend for The Phil and Jim Dandy Show production system",
    version="1.0.0"
)

# Enable CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173", "http://localhost:8080"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Path to the main Dandy Show system
DANDY_ROOT = Path("../../")

# Pydantic models
class EpisodeConfig(BaseModel):
    episode_id: str
    topic: str
    key_points: List[str]
    intensity: str = "medium"
    target_duration: int = 1800
    user_feature: Optional[Dict[str, Any]] = None

class ProductionJob(BaseModel):
    job_id: str
    status: str  # "queued", "running", "completed", "failed"
    config: EpisodeConfig
    progress: float = 0.0
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    created_at: float
    updated_at: float

# In-memory job storage (use Redis/database in production)
jobs: Dict[str, ProductionJob] = {}

def generate_job_id():
    return f"job_{int(time.time())}_{os.urandom(4).hex()}"

async def run_production_job(job_id: str, config: EpisodeConfig):
    """Background task to run episode production"""
    jobs[job_id].status = "running"
    jobs[job_id].progress = 0.1
    jobs[job_id].updated_at = time.time()

    # Create episode directory for persistence
    episode_dir = DANDY_ROOT / "episodes" / config.episode_id
    episode_dir.mkdir(parents=True, exist_ok=True)
    transcript_file = episode_dir / "live_transcript.jsonl"

    try:
        # Send initial status update
        await manager.broadcast_to_episode(config.episode_id, {
            "type": "episode_started",
            "episode_id": config.episode_id,
            "topic": config.topic,
            "timestamp": time.time()
        })

        # Import the worker dynamically to avoid circular imports
        import sys
        sys.path.insert(0, str(DANDY_ROOT))

        from dandy_podcast_worker import DandyPodcastWorker

        # Create line callback for real-time persistence
        transcript_lines = []
        def line_callback(line_data):
            # Persist to disk synchronously
            with open(transcript_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(line_data) + "\n")
            transcript_lines.append(line_data)

        # Initialize worker
        worker = DandyPodcastWorker(DANDY_ROOT)
        jobs[job_id].progress = 0.3

        # Send initialization update
        await manager.broadcast_to_episode(config.episode_id, {
            "type": "status_update",
            "message": "Initializing SKG systems...",
            "progress": 0.3,
            "timestamp": time.time()
        })

        # Create episode with live callback
        episode_data = worker.create_episode(config.dict(), line_callback=line_callback)
        jobs[job_id].progress = 0.9

        # Send all transcript lines at once (avoids timing issues with WebSocket connections)
        for i, line_data in enumerate(transcript_lines):
            await manager.broadcast_to_episode(config.episode_id, {
                "type": "transcript_update",
                "line": line_data,
                "progress": 0.5 + (i / len(transcript_lines)) * 0.4,
                "timestamp": time.time()
            })
            await asyncio.sleep(0.05)  # Small delay for realistic streaming

        # Send completion update
        await manager.broadcast_to_episode(config.episode_id, {
            "type": "status_update",
            "message": "Episode generation completed!",
            "progress": 0.9,
            "timestamp": time.time()
        })

        # Store result
        jobs[job_id].status = "completed"
        jobs[job_id].result = episode_data
        jobs[job_id].progress = 1.0

        # Send final completion
        await manager.broadcast_to_episode(config.episode_id, {
            "type": "episode_complete",
            "episode_id": config.episode_id,
            "audio_files": len(episode_data.get("audio_files", [])),
            "transcript_length": len(episode_data.get("transcript", [])),
            "timestamp": time.time()
        })

    except Exception as e:
        jobs[job_id].status = "failed"
        jobs[job_id].error = str(e)

        # Send error update
        await manager.broadcast_to_episode(config.episode_id, {
            "type": "episode_error",
            "episode_id": config.episode_id,
            "error": str(e),
            "timestamp": time.time()
        })

    jobs[job_id].updated_at = time.time()

@app.get("/")
async def root():
    return {
        "message": "Dandy Show Master API",
        "version": "1.0.0",
        "status": "operational",
        "endpoints": [
            "/produce - Start episode production",
            "/jobs - List production jobs",
            "/jobs/{job_id} - Get job status",
            "/stats - Get system statistics",
            "/health - Health check",
            "/security - Security audit status"
        ]
    }

@app.post("/produce")
async def start_production(config: EpisodeConfig, background_tasks: BackgroundTasks):
    """Start episode production in background"""
    job_id = generate_job_id()

    job = ProductionJob(
        job_id=job_id,
        status="queued",
        config=config,
        created_at=time.time(),
        updated_at=time.time()
    )

    jobs[job_id] = job

    # Start background production
    background_tasks.add_task(run_production_job, job_id, config)

    return {
        "message": "Production started",
        "job_id": job_id,
        "status": "queued",
        "estimated_duration": "2-5 minutes"
    }

@app.get("/jobs")
async def list_jobs():
    """List all production jobs"""
    return {
        "jobs": [
            {
                "job_id": job.job_id,
                "status": job.status,
                "episode_id": job.config.episode_id,
                "topic": job.config.topic,
                "progress": job.progress,
                "created_at": job.created_at,
                "updated_at": job.updated_at
            }
            for job in jobs.values()
        ]
    }

@app.get("/jobs/{job_id}")
async def get_job_status(job_id: str):
    """Get detailed job status"""
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")

    job = jobs[job_id]
    return {
        "job_id": job.job_id,
        "status": job.status,
        "progress": job.progress,
        "config": job.config.dict(),
        "result": job.result,
        "error": job.error,
        "created_at": job.created_at,
        "updated_at": job.updated_at
    }

@app.get("/stats")
async def get_system_stats():
    """Get system statistics"""
    try:
        import sys
        sys.path.insert(0, str(DANDY_ROOT))

        from dandy_podcast_worker import DandyPodcastWorker

        worker = DandyPodcastWorker(DANDY_ROOT)
        stats = worker.get_production_stats()

        # Add additional system info
        audio_dir = DANDY_ROOT / "audio_output"
        transcript_dir = DANDY_ROOT / "transcripts"

        audio_files = len(list(audio_dir.glob("*.mp3"))) if audio_dir.exists() else 0
        transcript_files = len(list(transcript_dir.glob("*.json"))) if transcript_dir.exists() else 0

        return {
            **stats,
            "audio_files_count": audio_files,
            "transcript_files_count": transcript_files,
            "system_health": "good"
        }

    except Exception as e:
        return {
            "error": f"Failed to get stats: {str(e)}",
            "system_health": "degraded"
        }

@app.get("/health")
async def health_check():
    """Comprehensive health check"""
    health_status = {
        "timestamp": time.time(),
        "overall_status": "healthy",
        "checks": {}
    }

    # Check directories
    dirs_to_check = ["audio_output", "transcripts", "skg_data", "logs"]
    for dir_name in dirs_to_check:
        dir_path = DANDY_ROOT / dir_name
        health_status["checks"][f"{dir_name}_dir"] = {
            "status": "ok" if dir_path.exists() else "missing",
            "path": str(dir_path)
        }

    # Check core files
    core_files = [
        "dandy_podcast_worker.py",
        "phil_skg/phil_dandy_skg.py", 
        "jim_skg/jim_dandy_skg.py"
    ]
    for file_name in core_files:
        file_path = DANDY_ROOT / file_name
        health_status["checks"][f"{file_name.replace('/', '_')}_file"] = {
            "status": "ok" if file_path.exists() else "missing",
            "path": str(file_path)
        }

    # Check Python imports
    try:
        import sys
        sys.path.insert(0, str(DANDY_ROOT))
        from dandy_podcast_worker import DandyPodcastWorker
        health_status["checks"]["python_imports"] = {"status": "ok"}
    except ImportError as e:
        health_status["checks"]["python_imports"] = {"status": "failed", "error": str(e)}
        health_status["overall_status"] = "degraded"

    # Determine overall status
    failed_checks = [k for k, v in health_status["checks"].items() if v.get("status") != "ok"]
    if failed_checks:
        health_status["overall_status"] = "degraded" if len(failed_checks) < 3 else "unhealthy"

    return health_status

@app.get("/security")
async def security_audit():
    """Run security audit"""
    try:
        # Run the security audit script
        audit_script = DANDY_ROOT / "security_audit.py"
        if not audit_script.exists():
            return {"status": "no_audit_script", "message": "Security audit script not found"}

        # Run audit check
        result = subprocess.run(
            ["python", str(audit_script), "check"],
            capture_output=True,
            text=True,
            cwd=str(DANDY_ROOT),
            timeout=30
        )

        return {
            "status": "completed",
            "exit_code": result.returncode,
            "output": result.stdout,
            "errors": result.stderr,
            "timestamp": time.time()
        }

    except subprocess.TimeoutExpired:
        return {"status": "timeout", "message": "Security audit timed out"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@app.get("/audio/{filename}")
async def get_audio_file(filename: str):
    """Serve audio files"""
    audio_path = DANDY_ROOT / "audio_output" / filename
    if not audio_path.exists():
        raise HTTPException(status_code=404, detail="Audio file not found")

    return FileResponse(
        path=audio_path,
        media_type="audio/mpeg",
        filename=filename
    )

@app.get("/library")
async def get_library():
    """Get episode library"""
    try:
        audio_dir = DANDY_ROOT / "audio_output"
        transcript_dir = DANDY_ROOT / "transcripts"

        episodes = []

        # Get audio files
        if audio_dir.exists():
            for audio_file in audio_dir.glob("*.mp3"):
                episode_id = audio_file.stem.split("_")[0] if "_" in audio_file.stem else audio_file.stem

                # Look for corresponding transcript
                transcript_file = transcript_dir / f"{episode_id}_transcript.json" if transcript_dir.exists() else None
                transcript_exists = transcript_file.exists() if transcript_file else False

                episodes.append({
                    "episode_id": episode_id,
                    "audio_file": audio_file.name,
                    "audio_size": audio_file.stat().st_size,
                    "has_transcript": transcript_exists,
                    "created": audio_file.stat().st_mtime
                })

        return {"episodes": episodes}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get library: {str(e)}")

@app.websocket("/ws/episode/{episode_id}")
async def episode_websocket_endpoint(websocket: WebSocket, episode_id: str):
    """WebSocket endpoint for episode-specific live monitoring"""
    await manager.connect(websocket, episode_id)
    print(f"WebSocket connected for episode: {episode_id}")

    try:
        while True:
            # Keep connection alive - updates will be sent from background tasks
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket, episode_id)
        print(f"WebSocket disconnected for episode: {episode_id}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)