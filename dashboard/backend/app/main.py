from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path
import json
import asyncio
from typing import List, Dict, Any, Optional
from datetime import datetime

from .models import EpisodeRequest, EpisodeResponse, ProductionStats
from .services.worker_service import WorkerService
from .services.audio_service import AudioService

app = FastAPI(
    title="Dandy Show Master API",
    description="FastAPI backend for The Phil and Jim Dandy Show production system",
    version="1.0.0"
)

# CORS middleware for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],  # React dev servers
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
worker_service = WorkerService(Path("../../"))  # Path to main Dandy Show directory
audio_service = AudioService(Path("../../audio_output"))

# WebSocket connection manager for live updates
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: Dict[str, Any]):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except:
                self.disconnect(connection)

manager = ConnectionManager()

@app.on_event("startup")
async def startup_event():
    """Initialize the worker service on startup"""
    try:
        await worker_service.initialize()
        print("✅ Dandy Show API initialized successfully")
    except Exception as e:
        print(f"❌ Failed to initialize worker service: {e}")

@app.get("/")
async def root():
    """API root endpoint"""
    return {
        "message": "Dandy Show Master API",
        "version": "1.0.0",
        "status": "operational"
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "services": {
            "worker": worker_service.is_ready(),
            "audio": audio_service.is_ready()
        }
    }

@app.get("/stats", response_model=ProductionStats)
async def get_production_stats():
    """Get current production statistics"""
    try:
        stats = await worker_service.get_stats()
        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get stats: {str(e)}")

@app.post("/produce", response_model=EpisodeResponse)
async def produce_episode(request: EpisodeRequest):
    """Create a new podcast episode"""
    try:
        # Broadcast production start
        await manager.broadcast({
            "type": "production_started",
            "episode_id": request.episode_id,
            "topic": request.topic,
            "timestamp": datetime.now().isoformat()
        })

        # Create episode
        episode_data = await worker_service.create_episode(request.dict())

        # Broadcast completion
        await manager.broadcast({
            "type": "production_completed",
            "episode_id": request.episode_id,
            "audio_files": len(episode_data.get("audio_files", [])),
            "transcript_length": len(episode_data.get("transcript", [])),
            "timestamp": datetime.now().isoformat()
        })

        return episode_data

    except Exception as e:
        # Broadcast error
        await manager.broadcast({
            "type": "production_error",
            "episode_id": request.episode_id,
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        })
        raise HTTPException(status_code=500, detail=f"Episode production failed: {str(e)}")

@app.get("/library")
async def get_episode_library():
    """Get list of all produced episodes"""
    try:
        episodes = await audio_service.get_episode_library()
        return {"episodes": episodes}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get library: {str(e)}")

@app.get("/episode/{episode_id}")
async def get_episode_details(episode_id: str):
    """Get detailed information about a specific episode"""
    try:
        episode = await audio_service.get_episode_details(episode_id)
        if not episode:
            raise HTTPException(status_code=404, detail="Episode not found")
        return episode
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get episode: {str(e)}")

@app.get("/audio/{filename}")
async def get_audio_file(filename: str):
    """Serve audio files"""
    try:
        file_path = audio_service.get_audio_file_path(filename)
        if not file_path.exists():
            raise HTTPException(status_code=404, detail="Audio file not found")

        # Return file directly (FastAPI will handle the response)
        return FileResponse(
            path=file_path,
            media_type="audio/mpeg",
            filename=filename
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to serve audio: {str(e)}")

@app.websocket("/ws/live-production")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for live production updates"""
    await manager.connect(websocket)
    try:
        while True:
            # Keep connection alive and listen for client messages
            data = await websocket.receive_text()
            # Could handle client commands here if needed
    except WebSocketDisconnect:
        manager.disconnect(websocket)

@app.websocket("/ws/episode/{episode_id}")
async def episode_websocket_endpoint(websocket: WebSocket, episode_id: str):
    """WebSocket endpoint for episode-specific live monitoring"""
    await websocket.accept()
    print(f"WebSocket connected for episode: {episode_id}")

    try:
        while True:
            # Keep connection alive - updates will be sent from background tasks
            await websocket.receive_text()
    except WebSocketDisconnect:
        print(f"WebSocket disconnected for episode: {episode_id}")

# Mount static files for serving audio (optional, can use nginx in production)
# app.mount("/audio", StaticFiles(directory="../../audio_output"), name="audio")