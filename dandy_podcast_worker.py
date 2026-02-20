# dandy_podcast_worker.py - Production Dandy Show System with Custom Voice Models & Broadcast Post-Processing
# Version: 3.0.0

from pathlib import Path
from typing import Dict, List, Optional, Any, Union, Callable, Tuple
from dataclasses import dataclass, asdict, field
from enum import Enum
from contextlib import contextmanager
import json
import logging
import hashlib
import uuid
import shutil
import tempfile
import threading
import subprocess
from datetime import datetime
from functools import wraps
import time
import os
import sys
# Ensure edge-tts is importable if installed as a source directory
EDGE_TTS_SRC = os.path.abspath(os.path.join(os.path.dirname(__file__), 'edge-tts', 'src'))
if EDGE_TTS_SRC not in sys.path:
    sys.path.insert(0, EDGE_TTS_SRC)
import re

# Type aliases for clarity
PathLike = Union[str, Path]

class ProductionStage(Enum):
    FOUNDATION = "foundation"
    STRUCTURE = "structure"
    VOICE = "voice"
    AUDIO_FINISH = "audio_finish"
    PRODUCTION = "production"

class AudioGenerationMethod(Enum):
    PYTTSX3 = "pyttsx3"
    FFMPEG_SILENCE = "ffmpeg_silence"
    MINIMAL_MP3 = "minimal_mp3"

@dataclass(frozen=True)
class EpisodeConfig:
    """Immutable episode configuration"""
    episode_id: str
    topic: str
    key_points: Tuple[str, ...] = field(default_factory=tuple)
    target_duration: int = 1800
    audience: str = "general"
    intensity: str = "medium"
    user_feature: Optional[Dict[str, Any]] = None
    output_format: str = "mp3"
    bitrate: str = "256k"  # Higher quality for broadcast
    post_process: bool = True  # Enable two-pass FFmpeg
    
    def __post_init__(self):
        if not self.episode_id or not isinstance(self.episode_id, str):
            raise ValueError("Valid episode_id (string) is required")
        if self.target_duration < 300 or self.target_duration > 7200:
            raise ValueError("Duration must be between 300 and 7200 seconds")
        if self.intensity not in ["low", "medium", "high"]:
            raise ValueError("Intensity must be 'low', 'medium', or 'high'")

@dataclass
class AudioSegmentMetadata:
    exchange_index: int
    speaker: str
    audio_file: str
    text: str
    duration_estimate: float
    generation_method: AudioGenerationMethod
    generation_timestamp: str
    checksum: str

@dataclass
class VoiceProfile:
    speaker: str
    model_path: Path
    rate: int  # WPM
    pitch: int
    volume: float
    emotion_prompt: str

def retry_on_exception(max_retries=3, delay=1.0, backoff=2.0, exceptions=(Exception,)):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            retry_delay = delay
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    if attempt == max_retries - 1:
                        raise
                    logger.warning(f"Attempt {attempt + 1} failed: {e}. Retrying...")
                    time.sleep(retry_delay)
                    retry_delay *= backoff
            return None
        return wrapper
    return decorator

@contextmanager
def atomic_file_write(filepath: Path, mode="wb"):
    """Atomic file writes using temp files"""
    tmp_path = filepath.with_suffix(f'.tmp_{uuid.uuid4().hex}')
    try:
        with open(tmp_path, mode) as f:
            yield f
        tmp_path.replace(filepath)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink()
        raise

class FFmpegPostProcessor:
    """Professional two-pass audio post-processing"""
    
    def __init__(self, base_path: Path, logger: logging.Logger):
        self.base_path = base_path
        self.logger = logger
        self.target_loudness = {"I": -16, "TP": -1.5, "LRA": 11}
    
    def process(self, input_file: Path, output_file: Path, voice_profile: str) -> Dict:
        """Two-pass pipeline: cleanup/analysis → dynamics/normalization"""
        
        with tempfile.TemporaryDirectory(dir=self.base_path) as temp_dir:
            temp_path = Path(temp_dir)
            
            # Pass 1: Spectral cleanup + loudness analysis
            self.logger.info("FFmpeg Pass 1: Spectral cleanup")
            pass1_out = temp_path / "pass1.wav"
            analysis = self._pass1_cleanup(input_file, pass1_out)
            
            # Pass 2: Dynamics + normalization
            self.logger.info("FFmpeg Pass 2: Dynamics & loudness")
            self._pass2_normalize(pass1_out, output_file, analysis, voice_profile)
            
            # Verify
            verification = self._verify(output_file)
            
            return {
                "measured_loudness": analysis.get("input_i"),
                "final_loudness": verification.get("input_i"),
                "compliant": self._check_compliance(verification),
                "true_peak": verification.get("input_tp")
            }
    
    def _pass1_cleanup(self, input_file: Path, output_file: Path) -> Dict:
        """Spectral cleanup and analysis"""
        filters = [
            "highpass=f=80:poles=2",  # Remove rumble
            "lowpass=f=8000:poles=2",  # Band-limit
            "afftdn=nr=15:nf=-25:bn=1",  # FFT denoise
            f"loudnorm=I={self.target_loudness['I']}:TP={self.target_loudness['TP']}:LRA={self.target_loudness['LRA']}:print_format=json:linear=true"
        ]
        
        cmd = [
            'ffmpeg', '-y', '-i', str(input_file),
            '-af', ",".join(filters),
            '-ar', '44100', '-ac', '2', '-c:a', 'pcm_s24le',
            str(output_file)
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        
        if result.returncode != 0:
            raise RuntimeError(f"FFmpeg Pass 1 failed: {result.stderr[-500:]}")
        
        return self._parse_loudnorm(result.stderr)
    
    def _pass2_normalize(self, input_file: Path, output_file: Path, 
                        analysis: Dict, voice_profile: str):
        """Dynamics processing with voice-specific compression"""
        
        # Voice-specific compand
        if "phil" in voice_profile:
            compand = "compand=attacks=0.1:decays=0.3:points=-70/-70|-40/-30|-20/-15|0/-10:soft-knee=3:gain=2"
        elif "jim" in voice_profile:
            compand = "compand=attacks=0.3:decays=0.8:points=-70/-70|-50/-45|-30/-25|0/-12:soft-knee=6"
        else:  # Bryan or default
            compand = "compand=attacks=0.2:decays=0.5:points=-70/-70|-40/-35|-20/-15|0/-12:soft-knee=3"
        
        loudnorm = (
            f"loudnorm=I={self.target_loudness['I']}:TP={self.target_loudness['TP']}:"
            f"LRA={self.target_loudness['LRA']}:measured_I={analysis.get('input_i', -23)}:"
            f"measured_TP={analysis.get('input_tp', -1)}:measured_LRA={analysis.get('input_lra', 7)}:"
            f"measured_thresh={analysis.get('input_thresh', -34)}:offset={analysis.get('target_offset', 0)}:linear=true"
        )
        
        filters = [
            "dynaudnorm=f=100:g=15:p=0.95:m=10:s=20",
            compand,
            loudnorm,
            "treble=gain=2:f=3000:width_type=h:width=2000"
        ]
        
        cmd = [
            'ffmpeg', '-y', '-i', str(input_file),
            '-af', ",".join(filters),
            '-ar', '44100', '-ac', '2',
            '-c:a', 'libmp3lame', '-q:a', '2',  # High quality MP3
            str(output_file)
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        
        if result.returncode != 0:
            raise RuntimeError(f"FFmpeg Pass 2 failed: {result.stderr[-500:]}")
    
    def _parse_loudnorm(self, stderr: str) -> Dict:
        """Parse loudnorm JSON from stderr"""
        try:
            # Extract JSON block
            match = re.search(r'\{[\s\S]*?\}', stderr)
            if match:
                return json.loads(match.group())
        except:
            pass
        return {}
    
    def _verify(self, filepath: Path) -> Dict:
        """Verify final loudness"""
        cmd = [
            'ffmpeg', '-i', str(filepath),
            '-af', f"loudnorm=I={self.target_loudness['I']}:print_format=json",
            '-f', 'null', '-'
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        return self._parse_loudnorm(result.stderr)
    
    def _check_compliance(self, m: Dict) -> bool:
        if not m:
            return False
        i_ok = -17 <= float(m.get('input_i', -99)) <= -15
        tp_ok = float(m.get('input_tp', 0)) <= -1.0
        return i_ok and tp_ok

class DandyPodcastWorker:
    def _generate_with_kokoro(self, text: str, profile: VoiceProfile, exchange_index: int, episode_id: str, staging_dir: Path) -> AudioSegmentMetadata:
        """Generate using Kokoro TTS with custom .pt voice"""
        import torch
        from kokoro.pipeline import KPipeline
        output_path = staging_dir / "raw_segments" / f"{episode_id}_{exchange_index:03d}_{profile.speaker.lower()}_kokoro.wav"
        output_path.parent.mkdir(exist_ok=True)
        # Load Kokoro pipeline
        pipeline = KPipeline(lang_code='a', repo_id='hexgrad/Kokoro-82M', device='cpu')
        # Load custom .pt voice
        voice_path = str(profile.model_path)
        if not os.path.exists(voice_path):
            raise RuntimeError(f"Voice model missing: {voice_path}")
        # Generate audio
        generator = pipeline(text, voice=voice_path)
        audio = None
        for _, _, audio_data in generator:
            audio = audio_data
            break
        if audio is None:
            raise RuntimeError("Kokoro TTS failed to generate audio")
        # Save audio
        import soundfile as sf
        sf.write(str(output_path), audio, 24000)
        duration = len(audio) / 24000
        return AudioSegmentMetadata(
            exchange_index=exchange_index,
            speaker=profile.speaker,
            audio_file=str(output_path),
            text=text,
            duration_estimate=duration,
            generation_method="kokoro",
            generation_timestamp=str(datetime.now()),
            checksum=""
        )
    """Complete production worker with custom voice models and broadcast processing"""
    
    def __init__(self, base_path: PathLike, config_path: Optional[Path] = None):
        self.correlation_id = str(uuid.uuid4())[:8]
        self.base_path = Path(base_path).resolve()
        self.logger = logging.getLogger("DandyWorker")
        self.logger.info(f"Initializing DandyWorker v3.0.0 [ID: {self.correlation_id}]")
        
        # Setup directories
        self.dirs = {
            "skg": self.base_path / "skg_data",
            "audio": self.base_path / "audio_output",
            "voices": self.base_path / "voices",  # Your .pt files go here
            "temp": self.base_path / "temp",
            "staging": self.base_path / "staging"
        }
        
        for d in self.dirs.values():
            d.mkdir(parents=True, exist_ok=True)
        
        # Load SKG systems (your existing files)
        self._init_skg_systems()
        
        # Voice model cache
        self._voice_model_cache = {}
        self.config = self._load_config(config_path)
        
        # Initialize post-processor
        from audio_post_processor import FFmpegPostProcessor
        self.post_processor = FFmpegPostProcessor(self.base_path, self.logger)
        
        self.stats = {"episodes_created": 0, "failed": 0}
    
    def _init_skg_systems(self):
        """Initialize Phil and Jim SKG"""
        try:
            from skg_data.phil.phil_dandy_skg import PhilDandySKG
            from skg_data.jim.jim_dandy_skg import JimDandySKG
            from dandy_communication_layer import DandyCommunicationLayer
            
            self.phil_skg = PhilDandySKG(self.dirs["skg"] / "phil")
            self.jim_skg = JimDandySKG(self.dirs["skg"] / "jim")
            self.communication_layer = DandyCommunicationLayer(self.phil_skg, self.jim_skg)
            self.logger.info("SKG systems loaded")
        except Exception as e:
            self.logger.error(f"SKG init failed: {e}")
            self._init_fallback_skg()
    
    def _init_fallback_skg(self):
        """Fallback if SKG files missing"""
        class MockSKG:
            def __init__(self, name):
                self.name = name
                self.current_state = {"mood": "neutral"}
        class MockComm:
            def orchestrate_banter(self, script, **kwargs):
                return [{"speaker": "Phil", "text": "Test", "emotional_state": {"enthusiasm": 5}}]
        
        self.phil_skg = MockSKG("Phil")
        self.jim_skg = MockSKG("Jim")
        self.communication_layer = MockComm()
    
    def _load_config(self, path: Optional[Path]) -> Dict:
        defaults = {
            "enable_post_process": True,
            "voice_format": "wav",  # Intermediate format
            "final_format": "mp3",
            "fallback_enabled": True
        }
        if path and path.exists():
            try:
                with open(path) as f:
                    defaults.update(json.load(f))
            except:
                pass
        return defaults
    
    def create_episode(self, episode_config: Dict, line_callback=None) -> Dict:
        """Main production pipeline"""
        threading.current_thread().name = f"Worker-{self.correlation_id}"
        start_time = time.time()
        
        config = EpisodeConfig(**episode_config)
        staging_dir = self.dirs["staging"] / str(uuid.uuid4())
        staging_dir.mkdir()
        
        try:
            # Pass 1-3: Generation
            foundation = self._foundation_pass(config)
            structure = self._structure_pass(config, foundation, line_callback)
            voice_data = self._voice_pass(config, structure, staging_dir)
            
            # Pass 4: Audio finishing with post-processing
            audio_finish = self._audio_finish_pass(config, voice_data, staging_dir)
            
            # Pass 5: Packaging
            production = self._production_pass(config, {
                "foundation": foundation,
                "structure": structure,
                "voice": voice_data,
                "audio_finish": audio_finish
            })
            
            final = self._validate_and_finalize(config, production, staging_dir)
            
            self.stats["episodes_created"] += 1
            self.logger.info(f"Episode complete in {time.time()-start_time:.1f}s")
            
            return final
            
        except Exception as e:
            self.stats["failed"] += 1
            self.logger.critical(f"Production failed: {e}", exc_info=True)
            shutil.rmtree(staging_dir, ignore_errors=True)
            raise
    
    def _foundation_pass(self, config: EpisodeConfig) -> Dict:
        """Establish foundation parameters"""
        return {
            "episode_theme": config.topic,
            "brother_moods": {
                "phil": getattr(self.phil_skg, 'current_state', {}).get('mood', 'enthusiastic'),
                "jim": getattr(self.jim_skg, 'current_state', {}).get('mood', 'pragmatic')
            },
            "target_duration": config.target_duration,
            "key_points": config.key_points
        }
    
    def _structure_pass(self, config: EpisodeConfig, foundation: Dict, line_callback) -> Dict:
        """Generate conversation with SKG"""
        script = {
            "topics": [config.topic],
            "key_points": foundation["key_points"],
            "brother_moods": foundation["brother_moods"]
        }
        
        try:
            conversation = self.communication_layer.orchestrate_banter(script, line_callback)
        except:
            conversation = self._fallback_conversation(config)
        
        voice_direction = self._extract_voice_direction(conversation)
        
        return {
            "conversation": conversation,
            "voice_direction": voice_direction,
            "metrics": {
                "exchange_count": len(conversation),
                "humor_peaks": len(self._identify_humor(conversation))
            }
        }
    
    def _extract_voice_direction(self, conversation: List[Dict]) -> Dict[str, VoiceProfile]:
        """Map SKG personality to voice profiles"""
        profiles = {}
        
        for speaker in ["Phil", "Jim", "Bryan"]:
            model_path = self.dirs["voices"] / f"{speaker.lower()}_voice.pt"
            
            if speaker == "Phil":
                # Extract from SKG: enthusiasm 1-10 → rate 150-300 WPM
                profiles[speaker] = VoiceProfile(
                    speaker=speaker,
                    model_path=model_path,
                    rate=150,  # Baseline from your PhilDandySKG
                    pitch=110,
                    volume=0.9,
                    emotion_prompt="[excitedly, with high energy]"
                )
            elif speaker == "Jim":
                # Your JimDandySKG: words_per_minute=90, deliberate
                profiles[speaker] = VoiceProfile(
                    speaker=speaker,
                    model_path=model_path,
                    rate=90,  # Deliberate from your JimDandySKG
                    pitch=85,
                    volume=0.8,
                    emotion_prompt="[measured, deliberate tone]"
                )
            else:  # Bryan
                profiles[speaker] = VoiceProfile(
                    speaker=speaker,
                    model_path=model_path,
                    rate=120,
                    pitch=95,
                    volume=0.85,
                    emotion_prompt="[narratively, with authority]"
                )
        
        # Override with actual SKG emotional states
        for exchange in conversation[:5]:
            spk = exchange.get("speaker")
            emotion = exchange.get("emotional_state", {})
            
            if spk == "Phil":
                enthusiasm = emotion.get("enthusiasm", 8)
                profiles[spk].rate = 150 + (enthusiasm * 15)  # 150-300 range
            elif spk == "Jim":
                pragmatism = emotion.get("pragmatism", 9)
                exasperation = emotion.get("exasperation_tolerance", 4)
                if exasperation < 4:
                    profiles[spk].rate = 110  # Faster when irritated
                    profiles[spk].emotion_prompt = "[dryly, with exasperation]"
        
        return profiles
    
    def _voice_pass(self, config: EpisodeConfig, structure: Dict, staging_dir: Path) -> Dict:
        """Generate voice audio using custom .pt models"""
        
        conversation = structure["conversation"]
        voice_profiles = structure["voice_direction"]
        segments = []
        
        for i, exchange in enumerate(conversation):
            speaker = exchange.get("speaker")
            if speaker not in voice_profiles:
                continue
            text = exchange.get("text", "")
            if not text:
                continue
            profile = voice_profiles[speaker]
            try:
                segment = self._generate_with_kokoro(
                    text=text,
                    profile=profile,
                    exchange_index=i,
                    episode_id=config.episode_id,
                    staging_dir=staging_dir
                )
                segments.append(segment)
            except Exception as e:
                self.logger.warning(f"Kokoro TTS failed ({e}), using edge-tts fallback")
                try:
                    segment = self._generate_with_edge(
                        text=text,
                        speaker=speaker,
                        idx=i,
                        episode_id=config.episode_id,
                        staging_dir=staging_dir
                    )
                    segments.append(segment)
                except Exception as edge_e:
                    self.logger.error(f"Edge TTS failed ({edge_e}), skipping segment for {speaker}")
                    continue
        
        return {
            "segments": [asdict(s) for s in segments],
            "total_duration": sum(s.duration_estimate for s in segments)
        }
    
    # ...existing code...
    
    def _generate_with_edge(self, text: str, speaker: str, idx: int, episode_id: str, staging_dir: Path) -> AudioSegmentMetadata:
        """Fallback to Edge TTS using edge-tts Python API"""
        import edge_tts
        import asyncio
        output_path = staging_dir / "raw_segments" / f"{episode_id}_{idx:03d}_{speaker.lower()}_edge.wav"
        output_path.parent.mkdir(exist_ok=True)
        # Use male voices for both Jim and Phil
        if speaker == "Phil":
            voice = "en-US-TonyNeural"
        elif speaker == "Jim":
            voice = "en-US-GuyNeural"
        else:
            voice = "en-US-DavisNeural"
        async def run_edge():
            communicate = edge_tts.Communicate(text, voice)
            await communicate.save(str(output_path))
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(run_edge())
        loop.close()
        if not output_path.exists():
            raise RuntimeError("Edge TTS fallback failed")
        return AudioSegmentMetadata(
            exchange_index=idx,
            speaker=speaker,
            audio_file=str(output_path),
            text=text,
            duration_estimate=len(text.split()) * 0.5,
            generation_method="edge-tts",
            generation_timestamp=str(datetime.now()),
            checksum=""
        )
    
    def _audio_finish_pass(self, config: EpisodeConfig, voice_data: Dict, 
                          staging_dir: Path) -> Dict[str, Any]:
        """Concatenate and post-process with two-pass FFmpeg"""
        
        # Concatenate raw segments
        raw_concat = staging_dir / "raw_concatenated.wav"
        self._concatenate_segments(voice_data["segments"], raw_concat)
        
        final_output = self.dirs["audio"] / f"{config.episode_id}_broadcast.mp3"
        
        if self.config["enable_post_process"]:
            # Two-pass professional processing
            process_result = self.post_processor.process_episode(
                input_file=raw_concat,
                output_file=final_output,
                voice_profile="phil_jim_mix"  # Could detect dominant speaker
            )
            
            return {
                "final_file": str(final_output),
                "processing": "two_pass_ffmpeg",
                "loudness_compliant": process_result.get("compliant"),
                "measured_lufs": process_result.get("final_loudness")
            }
        else:
            # Simple copy if post-processing disabled
            shutil.copy(raw_concat, final_output.with_suffix('.wav'))
            return {"final_file": str(final_output), "processing": "none"}
    
    def _concatenate_segments(self, segments: List[Dict], output: Path):
        """Gapless concatenation using FFmpeg concat demuxer"""
        
        list_file = output.with_suffix('.txt')
        segments_dir = output.parent / "segments_list"
        segments_dir.mkdir(exist_ok=True)
        
        try:
            # Write concat list
            with open(list_file, 'w') as f:
                for seg in segments:
                    path = Path(seg["audio_file"])
                    if path.exists():
                        f.write(f"file '{path}'\n")
            
            # Concatenate
            cmd = [
                'ffmpeg', '-y', '-f', 'concat', '-safe', '0',
                '-i', str(list_file),
                '-c', 'copy',
                str(output)
            ]
            subprocess.run(cmd, check=True, capture_output=True, timeout=120)
            
        finally:
            if list_file.exists():
                list_file.unlink()
    
    def _production_pass(self, config: EpisodeConfig, data: Dict) -> Dict:
        """Final packaging"""
        return {
            "episode_id": config.episode_id,
            "audio_file": data["audio_finish"].get("final_file"),
            "transcript": data["structure"]["conversation"],
            "metadata": {
                "duration": data["voice"].get("total_duration"),
                "exchanges": data["structure"]["metrics"]["exchange_count"],
                "processing": data["audio_finish"].get("processing")
            }
        }
    
    def _validate_and_finalize(self, config: EpisodeConfig, production: Dict, 
                              staging_dir: Path) -> Dict:
        """Validate and atomically move to final location"""
        
        audio_file = Path(production["audio_file"])
        if not audio_file.exists():
            raise RuntimeError("Final audio file missing")
        
        # Create episode package directory
        episode_dir = self.base_path / "episodes" / config.episode_id
        episode_dir.mkdir(parents=True, exist_ok=True)
        
        # Move final file
        final_dest = episode_dir / f"{config.episode_id}_final.mp3"
        shutil.move(str(audio_file), str(final_dest))
        
        # Write metadata
        meta_file = episode_dir / "metadata.json"
        with atomic_file_write(meta_file, 'w') as f:
            json.dump({**production, "final_file": str(final_dest)}, f, indent=2)
        
        # Cleanup staging
        shutil.rmtree(staging_dir, ignore_errors=True)
        
        return {**production, "final_file": str(final_dest), "episode_dir": str(episode_dir)}
    
    def _file_hash(self, filepath: Path) -> str:
        """SHA256 hash of file"""
        h = hashlib.sha256()
        with open(filepath, 'rb') as f:
            for chunk in iter(lambda: f.read(8192), b''):
                h.update(chunk)
        return h.hexdigest()[:16]
    
    def _fallback_conversation(self, config: EpisodeConfig) -> List[Dict]:
        """Emergency fallback conversation"""
        return [
            {"speaker": "Phil", "text": f"Welcome to the Dandy Show! Today: {config.topic}"},
            {"speaker": "Jim", "text": f"Let's explore {config.topic} with some common sense."}
        ]
    
    def _identify_humor(self, conversation: List[Dict]) -> List[Dict]:
        """Identify humor peaks"""
        peaks = []
        for i, ex in enumerate(conversation):
            text = ex.get("text", "")
            if "!" in text and len(text) > 20:
                peaks.append({"idx": i, "speaker": ex.get("speaker")})
        return peaks
    
    def get_production_stats(self) -> Dict:
        """Return current production statistics"""
        return self.stats.copy()

# Convenience function
def create_episode(base_path: PathLike, config: Dict, callback=None) -> Dict:
    worker = DandyPodcastWorker(base_path)
    return worker.create_episode(config, callback)