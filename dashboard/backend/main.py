# main.py - Dandy Show Production Studio v3.2.1
# Complete with full script editing, adjustments, and TTS integration

from fastapi import FastAPI, BackgroundTasks, HTTPException, WebSocket, WebSocketDisconnect, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any, Literal
import time
import asyncio
from pathlib import Path
import json
import os
import sys
import shutil
from datetime import datetime
import re

# WebSocket manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, List[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, episode_id: str):
        await websocket.accept()
        if episode_id not in self.active_connections:
            self.active_connections[episode_id] = []
        self.active_connections[episode_id].append(websocket)

    def disconnect(self, websocket: WebSocket, episode_id: str):
        if episode_id in self.active_connections:
            if websocket in self.active_connections[episode_id]:
                self.active_connections[episode_id].remove(websocket)

    async def broadcast_to_episode(self, episode_id: str, message: Dict[str, Any]):
        if episode_id in self.active_connections:
            dead = []
            for ws in self.active_connections[episode_id]:
                try:
                    await ws.send_json(message)
                except:
                    dead.append(ws)
            for d in dead:
                self.disconnect(d, episode_id)

manager = ConnectionManager()

app = FastAPI(
    title="Dandy Show Production Studio",
    description="Full script editing + Kokoro TTS v1.0 + Edge TTS v7.2.7",
    version="3.2.1"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

PROJECT_ROOT = Path(__file__).parent.resolve()
DANDY_ROOT = PROJECT_ROOT

# TTS CONFIGURATION
TTS_CONFIG = {
    "kokoro": {
        "version": "v1.0",
        "commit": "496dba11",
        "local_path": "C:/Users/bryan/The_Dandy_Show/kokoro/kokoro-tts"
    },
    "edge_tts": {
        "version": "v7.2.7"
    }
}

KOKORO_VOICES = {
    "jim": "C:/Users/bryan/The_Dandy_Show/kokoro/kokoro-tts/voices/pm_alex.bin",
    "phil": "C:/Users/bryan/The_Dandy_Show/kokoro/kokoro-tts/voices/bm_daniel.bin"
}

EDGE_BACKUP_VOICES = {
    "jim": "en-US-GuyNeural",
    "phil": "en-US-TonyNeural"
}

# Import SKGs and POEL
sys.path.insert(0, str(DANDY_ROOT / "skg_data" / "jim"))
sys.path.insert(0, str(DANDY_ROOT / "skg_data" / "phil"))
from jim_dandy_skg import JimDandySKG
from phil_dandy_skg import PhilDandySKG
from poel_system import POELSystem

jim_skg = JimDandySKG(DANDY_ROOT)
phil_skg = PhilDandySKG(DANDY_ROOT)
poel = POELSystem(DANDY_ROOT)

# PYDANTIC MODELS
class ScriptLine(BaseModel):
    speaker: Literal["phil", "jim", "both", "narrator"]
    text: str
    emotion: Optional[str] = "neutral"
    pause_after: Optional[float] = 0.5
    line_number: Optional[int] = None  # For ordering

class EpisodeConfig(BaseModel):
    episode_id: str
    title: str
    topic: str
    description: Optional[str] = ""
    key_points: List[str] = []
    target_duration: int = 1800
    intensity: Literal["low", "medium", "high"] = "medium"
    generation_mode: Literal["ai_generate", "script_feed", "hybrid"] = "ai_generate"
    provided_script: Optional[List[ScriptLine]] = None
    expand_short_script: Optional[bool] = False
    target_word_count: Optional[int] = None
    tech_showcase: Optional[Dict[str, Any]] = None
    custom_instructions: Optional[str] = ""

class EditRequest(BaseModel):
    episode_id: str
    edit_type: Literal["modify_line", "add_line", "remove_line", "reorder_lines", "regenerate_section", "expand_script", "adjust_tone"]
    line_index: Optional[int] = None
    new_content: Optional[ScriptLine] = None
    section_start: Optional[int] = None
    section_end: Optional[int] = None
    new_order: Optional[List[int]] = None  # For reordering
    tone_adjustment: Optional[str] = None  # "more_humorous", "more_serious", "faster_paced", etc.
    expansion_words: Optional[int] = None
    instructions: Optional[str] = ""

class ProductionJob(BaseModel):
    job_id: str
    status: str
    config: EpisodeConfig
    progress: float = 0.0
    current_stage: str = "initialized"
    script: Optional[List[Dict]] = None
    script_versions: List[Dict] = []  # Version history
    audio_segments: Optional[List[Dict]] = None
    final_audio: Optional[str] = None
    edit_history: List[Dict] = []
    customer_feedback: Optional[str] = None
    revision_count: int = 0
    error: Optional[str] = None
    created_at: float
    updated_at: float

jobs: Dict[str, ProductionJob] = {}

def generate_job_id():
    return f"job_{int(time.time())}_{os.urandom(4).hex()}"

def save_episode_data(episode_id: str, data: Dict):
    episode_dir = DANDY_ROOT / "episodes" / episode_id
    episode_dir.mkdir(parents=True, exist_ok=True)
    with open(episode_dir / "production_data.json", "w") as f:
        json.dump(data, f, indent=2, default=str)

def load_episode_data(episode_id: str) -> Optional[Dict]:
    data_file = DANDY_ROOT / "episodes" / episode_id / "production_data.json"
    if data_file.exists():
        with open(data_file) as f:
            return json.load(f)
    return None

def save_script_version(job: ProductionJob):
    """Save current script to version history"""
    version = {
        "version": len(job.script_versions) + 1,
        "timestamp": datetime.now().isoformat(),
        "script": job.script.copy() if job.script else [],
        "word_count": sum(len(line["text"].split()) for line in (job.script or []))
    }
    job.script_versions.append(version)

# TTS FUNCTIONS
async def synthesize_kokoro(text: str, voice_path: str, speed: float = 1.0, output_path: Path = None) -> bool:
    """Kokoro TTS v1.0 synthesis"""
    try:
        kokoro_local = Path(TTS_CONFIG["kokoro"]["local_path"])
        if kokoro_local.exists():
            sys.path.insert(0, str(kokoro_local))
        
        from kokoro import KPipeline
        import torch
        import torchaudio
        
        pipeline = KPipeline(lang_code='a')
        
        generator = pipeline(
            text, 
            voice=voice_path,
            speed=speed,
            split_pattern=r'\n+'
        )
        
        audio_segments = []
        for graphemes, phonemes, audio in generator:
            audio_segments.append(audio)
        
        if audio_segments and output_path:
            full_audio = torch.cat(audio_segments, dim=0)
            torchaudio.save(str(output_path), full_audio.unsqueeze(0), 24000)
            return True
        return False
        
    except Exception as e:
        print(f"[Kokoro] Synthesis failed: {e}")
        return False

async def synthesize_edge_tts(text: str, voice: str, output_path: Path) -> bool:
    """Edge TTS v7.2.7 backup synthesis"""
    try:
        import edge_tts
        
        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(str(output_path))
        return True
        
    except Exception as e:
        print(f"[Edge TTS] Synthesis failed: {e}")
        return False

async def synthesize_line_audio(line: Dict, output_path: Path) -> Dict:
    """Synthesize with Kokoro primary, Edge TTS backup"""
    speaker = line.get("speaker")
    text = line.get("text", "")
    emotion = line.get("emotion", "neutral")
    
    if speaker not in ["phil", "jim"]:
        speaker = "phil"
    
    # Speed configuration
    speed = 1.0
    if speaker == "phil":
        speed = 1.1
        if emotion == "excited":
            speed = 1.15
        elif emotion == "warm":
            speed = 1.05
    else:
        speed = 1.0
        if emotion == "pragmatic":
            speed = 0.95
        elif emotion == "skeptical":
            speed = 0.92
    
    # Try Kokoro
    kokoro_voice = KOKORO_VOICES.get(speaker)
    success = await synthesize_kokoro(text, kokoro_voice, speed, output_path)
    engine_used = "kokoro_v1.0"
    
    # Fallback to Edge
    if not success:
        edge_voice = EDGE_BACKUP_VOICES.get(speaker)
        success = await synthesize_edge_tts(text, edge_voice, output_path)
        engine_used = "edge_tts_v7.2.7"
    
    return {
        "success": success,
        "engine": engine_used,
        "speaker": speaker,
        "file": str(output_path) if success else None,
        "speed_applied": speed
    }

# SCRIPT GENERATION
def generate_ai_script(config: EpisodeConfig) -> List[ScriptLine]:
    """Generate script using SKGs"""
    script = []
    
    # Intro
    phil_intro = phil_skg.generate_response({"current_topic": config.topic, "stage": "intro"}, None)
    script.append(ScriptLine(speaker="phil", text=phil_intro["text"], emotion="enthusiastic"))
    
    jim_intro = jim_skg.generate_response({"current_topic": config.topic, "stage": "intro"}, phil_intro["text"])
    script.append(ScriptLine(speaker="jim", text=jim_intro["text"], emotion="measured"))
    
    # Content
    for point in config.key_points:
        phil_point = phil_skg.generate_response({"current_topic": point}, None)
        script.append(ScriptLine(speaker="phil", text=phil_point["text"], emotion="enthusiastic"))
        
        jim_response = jim_skg.generate_response({"current_topic": point}, phil_point["text"])
        script.append(ScriptLine(speaker="jim", text=jim_response["text"], emotion="pragmatic"))
        
        for _ in range(2):
            phil_follow = phil_skg.generate_response({"current_topic": point}, jim_response["text"])
            script.append(ScriptLine(speaker="phil", text=phil_follow["text"], emotion="enthusiastic"))
            
            jim_follow = jim_skg.generate_response({"current_topic": point}, phil_follow["text"])
            script.append(ScriptLine(speaker="jim", text=jim_follow["text"], emotion="pragmatic"))
            jim_response = jim_follow
    
    # Outro
    phil_outro = phil_skg.generate_response({"current_topic": config.topic, "stage": "outro"}, None)
    script.append(ScriptLine(speaker="phil", text=phil_outro["text"], emotion="warm"))
    
    jim_outro = jim_skg.generate_response({"current_topic": config.topic, "stage": "outro"}, phil_outro["text"])
    script.append(ScriptLine(speaker="jim", text=jim_outro["text"], emotion="warm"))
    
    return script

def expand_with_skgs(script: List[ScriptLine], target_words: int, config: EpisodeConfig) -> List[ScriptLine]:
    """Expand script to target word count"""
    current_words = sum(len(line.text.split()) for line in script)
    
    if current_words >= target_words:
        return script
    
    expanded = []
    topic = config.topic
    
    for i, line in enumerate(script):
        expanded.append(line)
        
        if i % 2 == 0 and current_words < target_words:
            if line.speaker == "jim":
                addition = phil_skg.generate_response({"current_topic": f"{topic}_expansion"}, line.text)
                new_line = ScriptLine(
                    speaker="phil",
                    text=addition["text"],
                    emotion=addition.get("voice_settings", {}).get("emotion", "enthusiastic")
                )
            else:
                addition = jim_skg.generate_response({"current_topic": f"{topic}_expansion"}, line.text)
                new_line = ScriptLine(
                    speaker="jim",
                    text=addition["text"],
                    emotion=addition.get("voice_settings", {}).get("emotion", "pragmatic")
                )
            
            expanded.append(new_line)
            current_words += len(new_line.text.split())
    
    return expanded

def adjust_script_tone(script: List[ScriptLine], adjustment: str) -> List[ScriptLine]:
    """Adjust script tone based on feedback"""
    adjusted = []
    
    for line in script:
        text = line.text
        emotion = line.emotion
        
        if adjustment == "more_humorous":
            if line.speaker == "phil":
                if "!" not in text:
                    text += "!"
                emotion = "excited"
            else:
                if "you know?" not in text:
                    text += " You know?"
                emotion = "dry_wit"
                
        elif adjustment == "more_serious":
            if line.speaker == "phil":
                text = text.replace("!", ".")
                emotion = "thoughtful"
            else:
                emotion = "analytical"
                
        elif adjustment == "faster_paced":
            # Shorten pauses
            line.pause_after = 0.2
            
        elif adjustment == "slower_paced":
            # Add more deliberate pauses
            line.pause_after = 1.0
            if line.speaker == "jim":
                emotion = "deliberate"
        
        adjusted.append(ScriptLine(
            speaker=line.speaker,
            text=text,
            emotion=emotion,
            pause_after=line.pause_after
        ))
    
    return adjusted

def regenerate_section(topic: str, start_speaker: str, num_lines: int = 4) -> List[ScriptLine]:
    """Regenerate a section with new content"""
    new_lines = []
    current_speaker = start_speaker
    
    for _ in range(num_lines):
        if current_speaker == "phil":
            response = phil_skg.generate_response({"current_topic": topic}, None)
            new_lines.append(ScriptLine(
                speaker="phil",
                text=response["text"],
                emotion=response.get("voice_settings", {}).get("emotion", "enthusiastic")
            ))
            current_speaker = "jim"
        else:
            prev_text = new_lines[-1].text if new_lines else ""
            response = jim_skg.generate_response({"current_topic": topic}, prev_text)
            new_lines.append(ScriptLine(
                speaker="jim",
                text=response["text"],
                emotion=response.get("voice_settings", {}).get("emotion", "pragmatic")
            ))
            current_speaker = "phil"
    
    return new_lines

# API ENDPOINTS

@app.post("/episodes/create")
async def create_episode(config: EpisodeConfig):
    """Create new episode"""
    job_id = generate_job_id()
    
    job = ProductionJob(
        job_id=job_id,
        status="created",
        config=config,
        created_at=time.time(),
        updated_at=time.time()
    )
    
    jobs[job_id] = job
    
    save_episode_data(config.episode_id, {
        "job_id": job_id,
        "config": config.dict(),
        "status": "created"
    })
    
    return {
        "job_id": job_id,
        "episode_id": config.episode_id,
        "status": "created",
        "message": "Episode created. Generate script or provide your own."
    }

@app.post("/episodes/generate-script")
async def generate_script(job_id: str):
    """Generate initial script"""
    if job_id not in jobs:
        raise HTTPException(404, "Job not found")
    
    job = jobs[job_id]
    job.status = "generating_script"
    
    try:
        if job.config.generation_mode == "ai_generate":
            script_lines = generate_ai_script(job.config)
        elif job.config.provided_script:
            script_lines = job.config.provided_script
            if job.config.expand_short_script and job.config.target_word_count:
                script_lines = expand_with_skgs(script_lines, job.config.target_word_count, job.config)
        else:
            raise HTTPException(400, "No script or generation mode specified")
        
        # Add line numbers
        for i, line in enumerate(script_lines):
            line.line_number = i + 1
        
        job.script = [s.dict() for s in script_lines]
        save_script_version(job)
        job.status = "script_ready"
        job.updated_at = time.time()
        
        save_episode_data(job.config.episode_id, {
            "job_id": job_id,
            "script": job.script,
            "script_versions": [v.dict() for v in job.script_versions],
            "status": "script_ready"
        })
        
        return {
            "status": "script_ready",
            "script": job.script,
            "word_count": sum(len(s["text"].split()) for s in job.script),
            "estimated_duration": sum(len(s["text"].split()) for s in job.script) / 150 * 60,
            "version": 1
        }
        
    except Exception as e:
        job.status = "failed"
        job.error = str(e)
        raise HTTPException(500, f"Script generation failed: {e}")

@app.post("/episodes/edit-script")
async def edit_script(edit: EditRequest):
    """
    Full script editing capabilities:
    - Modify individual lines
    - Add new lines
    - Remove lines
    - Reorder lines
    - Regenerate sections
    - Expand script
    - Adjust tone
    """
    # Find job by episode_id
    job = None
    for j in jobs.values():
        if j.config.episode_id == edit.episode_id:
            job = j
            break
    
    if not job:
        raise HTTPException(404, "Episode not found")
    
    if not job.script:
        raise HTTPException(400, "No script to edit")
    
    # Save current version before editing
    save_script_version(job)
    
    edit_record = {
        "timestamp": datetime.now().isoformat(),
        "type": edit.edit_type,
        "details": edit.dict(exclude_unset=True),
        "version_before": len(job.script_versions)
    }
    
    # APPLY EDITS
    if edit.edit_type == "modify_line" and edit.line_index is not None:
        if 0 <= edit.line_index < len(job.script):
            if edit.new_content:
                job.script[edit.line_index] = edit.new_content.dict()
                job.script[edit.line_index]["line_number"] = edit.line_index + 1
    
    elif edit.edit_type == "add_line" and edit.line_index is not None:
        new_line = edit.new_content.dict() if edit.new_content else {
            "speaker": "phil",
            "text": "[New line]",
            "emotion": "neutral",
            "pause_after": 0.5
        }
        new_line["line_number"] = edit.line_index + 1
        job.script.insert(edit.line_index, new_line)
        # Renumber lines
        for i, line in enumerate(job.script):
            line["line_number"] = i + 1
    
    elif edit.edit_type == "remove_line" and edit.line_index is not None:
        if 0 <= edit.line_index < len(job.script):
            job.script.pop(edit.line_index)
            # Renumber
            for i, line in enumerate(job.script):
                line["line_number"] = i + 1
    
    elif edit.edit_type == "reorder_lines" and edit.new_order:
        # new_order is list of indices in new order
        reordered = [job.script[i] for i in edit.new_order if 0 <= i < len(job.script)]
        job.script = reordered
        for i, line in enumerate(job.script):
            line["line_number"] = i + 1
    
    elif edit.edit_type == "regenerate_section":
        # Regenerate content between section_start and section_end
        start = edit.section_start or 0
        end = edit.section_end or len(job.script)
        
        # Determine topic from context
        topic = job.config.topic
        start_speaker = job.script[start]["speaker"] if start < len(job.script) else "phil"
        
        new_section = regenerate_section(topic, start_speaker, end - start)
        
        # Replace section
        job.script = job.script[:start] + [s.dict() for s in new_section] + job.script[end:]
        for i, line in enumerate(job.script):
            line["line_number"] = i + 1
    
    elif edit.edit_type == "expand_script":
        # Expand to target word count
        current_script = [ScriptLine(**s) for s in job.script]
        target = edit.expansion_words or job.config.target_word_count or 2500
        expanded = expand_with_skgs(current_script, target, job.config)
        job.script = [s.dict() for s in expanded]
        for i, line in enumerate(job.script):
            line["line_number"] = i + 1
    
    elif edit.edit_type == "adjust_tone" and edit.tone_adjustment:
        current_script = [ScriptLine(**s) for s in job.script]
        adjusted = adjust_script_tone(current_script, edit.tone_adjustment)
        job.script = [s.dict() for s in adjusted]
    
    job.edit_history.append(edit_record)
    job.revision_count += 1
    job.updated_at = time.time()
    job.status = "script_ready"  # Reset to ready for review
    
    # Save
    save_episode_data(edit.episode_id, {
        "job_id": job.job_id,
        "script": job.script,
        "edit_history": job.edit_history,
        "revision_count": job.revision_count,
        "script_versions": [v.dict() for v in job.script_versions],
        "status": "script_ready"
    })
    
    return {
        "status": "edited",
        "script": job.script,
        "word_count": sum(len(s["text"].split()) for s in job.script),
        "estimated_duration": sum(len(s["text"].split()) for s in job.script) / 150 * 60,
        "revision": job.revision_count,
        "edit_applied": edit.edit_type,
        "version_count": len(job.script_versions)
    }

@app.get("/episodes/{episode_id}/script-versions")
async def get_script_versions(episode_id: str):
    """Get all versions of script for comparison/rollback"""
    job = None
    for j in jobs.values():
        if j.config.episode_id == episode_id:
            job = j
            break
    
    if not job:
        raise HTTPException(404, "Episode not found")
    
    return {
        "current_version": len(job.script_versions),
        "versions": [
            {
                "version": v["version"],
                "timestamp": v["timestamp"],
                "word_count": v["word_count"],
                "preview": v["script"][0]["text"][:50] if v["script"] else "Empty"
            }
            for v in job.script_versions
        ],
        "can_rollback": len(job.script_versions) > 1
    }

@app.post("/episodes/{episode_id}/rollback")
async def rollback_script(episode_id: str, version: int):
    """Rollback to previous script version"""
    job = None
    for j in jobs.values():
        if j.config.episode_id == episode_id:
            job = j
            break
    
    if not job:
        raise HTTPException(404, "Episode not found")
    
    # Find version
    target_version = None
    for v in job.script_versions:
        if v["version"] == version:
            target_version = v
            break
    
    if not target_version:
        raise HTTPException(404, f"Version {version} not found")
    
    # Save current before rollback
    save_script_version(job)
    
    # Rollback
    job.script = target_version["script"]
    job.edit_history.append({
        "timestamp": datetime.now().isoformat(),
        "type": "rollback",
        "rolled_to_version": version
    })
    
    return {
        "status": "rolled_back",
        "current_version": version,
        "script": job.script
    }

@app.post("/episodes/{episode_id}/customer-feedback")
async def add_customer_feedback(episode_id: str, feedback: str):
    """Add customer feedback for revisions"""
    job = None
    for j in jobs.values():
        if j.config.episode_id == episode_id:
            job = j
            break
    
    if not job:
        raise HTTPException(404, "Episode not found")
    
    job.customer_feedback = feedback
    
    return {
        "status": "feedback_recorded",
        "feedback": feedback,
        "suggested_edits": generate_suggested_edits(feedback, job.script)
    }

def generate_suggested_edits(feedback: str, script: List[Dict]) -> List[Dict]:
    """Generate suggested edits based on customer feedback"""
    suggestions = []
    feedback_lower = feedback.lower()
    
    if any(word in feedback_lower for word in ["short", "longer", "expand", "more"]):
        suggestions.append({
            "type": "expand_script",
            "description": "Expand script for more content",
            "endpoint": "/episodes/edit-script",
            "payload": {
                "edit_type": "expand_script",
                "expansion_words": sum(len(s["text"].split()) for s in script) + 500
            }
        })
    
    if any(word in feedback_lower for word in ["funny", "humor", "joke", "wit"]):
        suggestions.append({
            "type": "adjust_tone",
            "description": "Make script more humorous",
            "endpoint": "/episodes/edit-script",
            "payload": {
                "edit_type": "adjust_tone",
                "tone_adjustment": "more_humorous"
            }
        })
    
    if any(word in feedback_lower for word in ["serious", "professional", "tone down"]):
        suggestions.append({
            "type": "adjust_tone",
            "description": "Make script more serious",
            "endpoint": "/episodes/edit-script",
            "payload": {
                "edit_type": "adjust_tone",
                "tone_adjustment": "more_serious"
            }
        })
    
    if any(word in feedback_lower for word in ["reorder", "move", "sequence"]):
        suggestions.append({
            "type": "manual_reorder",
            "description": "Use script editor to reorder lines",
            "endpoint": "/episodes/edit-script",
            "payload": {
                "edit_type": "reorder_lines",
                "new_order": []  # User provides
            }
        })
    
    return suggestions

@app.post("/episodes/produce")
async def produce_episode(job_id: str, background_tasks: BackgroundTasks):
    """Start audio production"""
    if job_id not in jobs:
        raise HTTPException(404, "Job not found")
    
    job = jobs[job_id]
    if not job.script:
        raise HTTPException(400, "No script to produce")
    
    job.status = "producing"
    background_tasks.add_task(run_production, job_id)
    
    return {
        "status": "producing",
        "message": f"Audio production started with Kokoro v{TTS_CONFIG['kokoro']['version']}"
    }

async def run_production(job_id: str):
    """Production with Kokoro + Edge TTS"""
    job = jobs[job_id]
    config = job.config
    
    try:
        await manager.broadcast_to_episode(config.episode_id, {
            "type": "production_started",
            "episode_id": config.episode_id,
            "total_lines": len(job.script)
        })
        
        episode_dir = DANDY_ROOT / "episodes" / config.episode_id
        audio_dir = episode_dir / "audio"
        audio_dir.mkdir(parents=True, exist_ok=True)
        
        audio_segments = []
        engine_stats = {"kokoro_v1.0": 0, "edge_tts_v7.2.7": 0}
        
        for i, line in enumerate(job.script):
            progress = (i / len(job.script)) * 100
            job.progress = progress / 100
            
            await manager.broadcast_to_episode(config.episode_id, {
                "type": "line_processing",
                "current_line": i + 1,
                "total_lines": len(job.script),
                "speaker": line["speaker"],
                "progress": progress
            })
            
            output_file = audio_dir / f"line_{i:04d}_{line['speaker']}.mp3"
            result = await synthesize_line_audio(line, output_file)
            
            audio_segments.append({
                "line_index": i,
                "speaker": line["speaker"],
                "file": str(result["file"]) if result["success"] else None,
                "engine_used": result["engine"],
                "success": result["success"]
            })
            
            if result["success"]:
                engine_stats[result["engine"]] += 1
            
            job.updated_at = time.time()
        
        # Combine audio
        final_audio = await combine_audio_files(audio_segments, episode_dir / "final.mp3")
        
        job.final_audio = str(final_audio) if final_audio else None
        job.status = "completed"
        job.progress = 1.0
        
        # POEL analysis
        poel.analyze_episode_performance({
            "episode_id": config.episode_id,
            "script": job.script,
            "audio_segments": audio_segments
        })
        
        await manager.broadcast_to_episode(config.episode_id, {
            "type": "production_complete",
            "episode_id": config.episode_id,
            "final_audio": job.final_audio,
            "engine_usage": engine_stats
        })
        
        save_episode_data(config.episode_id, {
            "job_id": job_id,
            "script": job.script,
            "final_audio": job.final_audio,
            "engine_stats": engine_stats,
            "status": "completed"
        })
        
    except Exception as e:
        job.status = "failed"
        job.error = str(e)
        await manager.broadcast_to_episode(config.episode_id, {
            "type": "production_error",
            "error": str(e)
        })

async def combine_audio_files(segments: List[Dict], output_path: Path) -> Optional[Path]:
    """Combine audio segments"""
    try:
        from pydub import AudioSegment
        
        combined = AudioSegment.empty()
        
        for seg in segments:
            if seg.get("file") and Path(seg["file"]).exists():
                audio = AudioSegment.from_mp3(seg["file"])
                combined += audio
                combined += AudioSegment.silent(duration=500)
        
        combined.export(str(output_path), format="mp3")
        return output_path
        
    except Exception as e:
        print(f"[Combine] Failed: {e}")
        return None

@app.get("/episodes/{episode_id}/export")
async def export_episode(episode_id: str, format: str = "json"):
    """Export in multiple formats"""
    data = load_episode_data(episode_id)
    if not data:
        raise HTTPException(404, "Episode not found")
    
    if format == "json":
        return data
    
    elif format == "txt":
        script = data.get("script", [])
        text = f"THE PHIL AND JIM DANDY SHOW\nEpisode: {episode_id}\n\n"
        for line in script:
            text += f"{line['speaker'].upper()}: {line['text']}\n\n"
        return {"format": "txt", "content": text}
    
    elif format == "srt":
        return generate_srt(data.get("script", []))
    
    elif format == "csv":
        import csv
        import io
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["line_number", "speaker", "text", "emotion"])
        for line in data.get("script", []):
            writer.writerow([line.get("line_number"), line["speaker"], line["text"], line.get("emotion")])
        return {"format": "csv", "content": output.getvalue()}
    
    return data

def generate_srt(script: List[Dict]) -> Dict:
    """Generate SRT subtitles"""
    srt_content = ""
    current_time = 0
    
    for i, line in enumerate(script, 1):
        words = len(line["text"].split())
        duration = max(2, int((words / 150) * 60))
        
        start = format_srt_time(current_time)
        end = format_srt_time(current_time + duration)
        
        srt_content += f"{i}\n{start} --> {end}\n{line['speaker'].upper()}: {line['text']}\n\n"
        current_time += duration
    
    return {"format": "srt", "content": srt_content}

def format_srt_time(seconds: int) -> str:
    hrs = seconds // 3600
    mins = (seconds % 3600) // 60
    secs = seconds % 60
    return f"{hrs:02d}:{mins:02d}:{secs:02d},000"

@app.get("/library")
async def get_library():
    """Get all episodes"""
    episodes_dir = DANDY_ROOT / "episodes"
    episodes = []
    
    if episodes_dir.exists():
        for ep_dir in episodes_dir.iterdir():
            if ep_dir.is_dir():
                data = load_episode_data(ep_dir.name)
                if data:
                    episodes.append({
                        "episode_id": ep_dir.name,
                        "title": data.get("config", {}).get("title", "Untitled"),
                        "topic": data.get("config", {}).get("topic", ""),
                        "status": data.get("status"),
                        "revision_count": data.get("revision_count", 0),
                        "has_audio": data.get("final_audio") is not None,
                        "word_count": sum(len(s["text"].split()) for s in data.get("script", [])) if data.get("script") else 0
                    })
    
    return {"episodes": sorted(episodes, key=lambda x: x.get("created_at", ""), reverse=True)}

@app.get("/episodes/{episode_id}/script")
async def get_script(episode_id: str):
    """Get current script"""
    data = load_episode_data(episode_id)
    if not data:
        raise HTTPException(404, "Episode not found")
    
    return {
        "episode_id": episode_id,
        "script": data.get("script", []),
        "status": data.get("status"),
        "word_count": sum(len(s["text"].split()) for s in data.get("script", [])) if data.get("script") else 0,
        "revision_count": data.get("revision_count", 0)
    }

@app.get("/audio/{episode_id}/final.mp3")
async def get_final_audio(episode_id: str):
    """Serve final audio file"""
    data = load_episode_data(episode_id)
    if not data or not data.get("final_audio"):
        raise HTTPException(404, "Audio not found")
    
    audio_path = DANDY_ROOT / data["final_audio"]
    if not audio_path.exists():
        raise HTTPException(404, "Audio file missing")
    
    return FileResponse(
        path=audio_path,
        media_type="audio/mpeg",
        filename=f"dandy_show_{episode_id}.mp3"
    )

@app.websocket("/ws/{episode_id}")
async def websocket_endpoint(websocket: WebSocket, episode_id: str):
    await manager.connect(websocket, episode_id)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket, episode_id)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)