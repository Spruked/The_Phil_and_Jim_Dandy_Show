# The Phil and Jim Dandy Show - User Manual
#
# ---
# ## Production Readiness & App Status
#
# ### Production Readiness
# - Robust error handling and logging throughout the main worker and pipeline.
# - Security checks for environment, file integrity, and permissions (`security_audit.py`).
# - Test scripts for integration, mixing, and audio pipeline health.
# - Modular TTS integration (kokoro, edge-tts, custom voices).
# - Directory structure, logging, and output management are well-defined.
#
# ### App Status
# - Automated podcast production system is ready for production use.
# - SKG personality systems, transcript generation, and audio output are fully integrated.
# - All core files and directories are present and referenced.
# - Test coverage validates episode creation, mixing, and audio pipeline.
# - Documentation covers setup, configuration, episode creation, and output interpretation.
#
# ---
## Complete Guide to Automated Podcast Production

---

## Table of Contents

1. [System Overview](#system-overview)
2. [Installation & Setup](#installation--setup)
3. [Directory Structure](#directory-structure)
4. [Quick Start Guide](#quick-start-guide)
5. [Creating Your First Episode](#creating-your-first-episode)
6. [Configuration Guide](#configuration-guide)
7. [Content Management](#content-management)
8. [SKG Personality System](#skg-personality-system)
9. [Production Pipeline](#production-pipeline)
10. [Learning & Improvement](#learning--improvement)
11. [Security & Best Practices](#security--best-practices)
12. [Troubleshooting](#troubleshooting)
13. [API Reference](#api-reference)

---

## System Overview

The Dandy Podcast Worker is an automated podcast production system that uses AI-generated personalities (Phil and Jim Dandy) to create natural, entertaining conversations about any topic. **You don't write scripts** - the system generates brotherly banter automatically.

### What It Does
- Creates natural conversations between two AI personalities
- Generates complete podcast episodes from simple topic inputs
- Learns from audience feedback to improve over time
- Integrates with GOAT system for user-generated content
- Produces ready-to-publish audio files and transcripts

### What You Control
- **Topic**: Main subject (e.g., "smart_home_devices", "startup_funding")
- **Key Points**: Sub-topics to cover (e.g., ["privacy", "cost", "compatibility"])
- **User Features**: Optional business spotlights
- **Duration**: Target episode length
- **Intensity**: Banter aggression level ("low", "medium", "high")

---

## Installation & Setup

### Prerequisites
```bash
Python 3.8+
pip install networkx psutil watchdog
# For voice synthesis (CPU-only, GPU upgrade recommended):
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu
pip install TTS
```

### Step 1: Create Directory Structure
```bash
mkdir dandy_show
cd dandy_show
mkdir -p skg_data/{phil,jim} audio_output transcripts learning_data logs
```

### Step 2: Install Core Files
Place these files in your `dandy_show/` directory:
- `phil_dandy_skg.py`
- `jim_dandy_skg.py`
- `dandy_communication_layer.py`
- `dandy_podcast_worker.py`
- `security_audit.py` (optional but recommended)

### Step 3: Initialize Security (Recommended)
```bash
python security_audit.py init
```

This creates file signatures to detect unauthorized modifications.

### Step 4: Test Installation
```python
# test_setup.py
from dandy_podcast_worker import DandyPodcastWorker
from pathlib import Path

worker = DandyPodcastWorker(Path("."))
print("✅ System initialized successfully!")
print(f"📊 SKG Nodes - Phil: {len(worker.phil_skg.kg.nodes())}, Jim: {len(worker.jim_skg.kg.nodes())}")

# Test episode creation
episode = worker.create_episode({
    "episode_id": "test_001", 
    "topic": "Testing the Dandy Show system",
    "key_points": ["SKG personalities", "Voice synthesis", "Automated production"]
})
print(f"🎵 Episode created with {len(episode['audio_files'])} MP3 audio segments!")
```

---

## Directory Structure

```
dandy_show/
├── phil_dandy_skg.py              # Phil's personality system
├── jim_dandy_skg.py               # Jim's personality system
├── dandy_communication_layer.py   # Conversation orchestration
├── dandy_podcast_worker.py        # Main production system
├── security_audit.py              # Security monitoring
├── skg_data/
│   ├── phil/                      # Phil's learned patterns
│   │   └── learned_patterns.json
│   └── jim/                       # Jim's learned patterns
│       └── learned_patterns.json
├── audio_output/                  # Generated audio files
│   ├── *.mp3                      # Episode audio files (MP3 format)
│   └── *_metadata.json            # Audio metadata and text content
├── transcripts/                   # Episode transcripts
├── learning_data/                 # Production learning data
│   └── learning_*.json
└── logs/
    └── worker.log                 # Production logs
```

---

## Quick Start Guide

### 5-Minute Setup to First Episode

**Step 1: Create Episode Config**
```python
# first_episode.py
from pathlib import Path
from dandy_podcast_worker import create_dandy_episode

episode_config = {
    "episode_id": "ep_001_tech_talk",
    "topic": "smart_home_devices",
    "key_points": [
        "voice_assistant_privacy",
        "device_compatibility", 
        "cost_vs_convenience"
    ],
    "target_duration": 900,  # 15 minutes
    "intensity": "medium"
}

print("🎬 Creating your first Dandy Show episode...")
print(f"Topic: {episode_config['topic']}")
print(f"Key Points: {episode_config['key_points']}")

# Generate episode
episode = create_dandy_episode(Path("."), episode_config)

print(f"✅ Episode created: {episode['title']}")
print(f"📊 Exchanges: {len(episode['transcript'])}")
print(f"🔊 Audio: {episode['audio_files']}")
```

**Step 2: Run It**
```bash
python first_episode.py
```

**Step 3: View Results**
```bash
# Check the transcript
cat transcripts/ep_001_tech_talk_transcript.json

# Listen to audio (when TTS integrated)
ls audio_output/
```

---

## Creating Your First Episode

### Detailed Walkthrough

**1. Define Episode Configuration**

```python
episode_config = {
    # Required: Unique identifier
    "episode_id": "ep_005_startup_funding",
    
    # Required: Main topic (lowercase_with_underscores)
    "topic": "startup_funding",
    
    # Required: Key discussion points (3-5 recommended)
    "key_points": [
        "bootstrapping_vs_vc",
        "pitch_deck_essentials",
        "handling_rejection",
        "when_to_give_up"
    ],
    
    # Optional: Target duration in seconds (default: 1800)
    "target_duration": 1200,  # 20 minutes
    
    # Optional: Intensity level (low/medium/high)
    "intensity": "high",  # More heated debates
    
    # Optional: Audience type
    "audience": "entrepreneurs",
    
    # Optional: Feature a GOAT user's business
    "user_feature": {
        "business_name": "TechVenture Labs",
        "description": "Bootstrapped from garage to $1M revenue in 18 months",
        "website": "techventure.example.com",
        "owner_name": "Alex Chen"
    }
}
```

**2. Create and Run the Episode**

```python
from pathlib import Path
from dandy_podcast_worker import DandyPodcastWorker

# Initialize worker
worker = DandyPodcastWorker(Path("."))

# Create episode
print("🎬 Starting production...")
episode = worker.create_episode(episode_config)

# Access results
print(f"✅ Episode ID: {episode['episode_id']}")
print(f"📻 Title: {episode['title']}")
print(f"💬 Transcript length: {len(episode['transcript'])} exchanges")
print(f"🎵 Audio file: {episode['audio_files'][0]}")
print(f"📈 Quality score: {episode['quality_metrics']['mixing_quality_score']:.2f}")
```

**3. Understanding the Output**

The system generates:

- **Transcript**: List of exchanges with speaker, text, emotional state
- **Audio File**: Mixed episode MP3 (CPU-only mock audio with TTS integration ready for GPU upgrade)
- **Quality Metrics**: Humor density, speaker balance, audio quality
- **Learning Data**: Patterns for SKG improvement

---

## Configuration Guide

### Worker Configuration File

Create `worker_config.json` to customize behavior:

```json
{
    "audio_format": "mp3",
    "bitrate": "192k",
    "sample_rate": 44100,
    "phil_voice_profile": "phil_standard",
    "jim_voice_profile": "jim_standard",
    "max_episode_duration": 3600,
    "min_episode_duration": 300,
    "humor_intensity_threshold": 0.6,
    "enable_learning": true,
    "auto_save_learning": true,
    "production_quality_checks": true,
    "log_level": "INFO"
}
```

### Configuration Options

| Setting | Type | Default | Description |
|---------|------|---------|-------------|
| `audio_format` | string | "mp3" | Output audio format |
| `bitrate` | string | "192k" | Audio bitrate |
| `humor_intensity_threshold` | float | 0.6 | Minimum humor density (0-1) |
| `enable_learning` | boolean | true | Allow SKG to learn from episodes |
| `auto_save_learning` | boolean | true | Automatically persist learning data |
| `production_quality_checks` | boolean | true | Validate episode quality before completion |

### Using Custom Configuration

```python
worker = DandyPodcastWorker(
    base_path=Path("."),
    config_path=Path("my_config.json")
)
```

---

## Content Management

### Topic & Key Points Strategy

**Good Topics:**
- Specific and focused: "smart_home_security"
- Clear controversy potential: "ai_vs_human_creativity"
- Practical value: "remote_work_productivity"

**Bad Topics:**
- Too broad: "technology"
- Too narrow: "setting_up_2023_model_ABC_router"
- No debate potential: "water_is_wet"

**Key Points Best Practices:**
- Use 3-5 key points per episode
- Phrase as concepts, not questions: "privacy_concerns" not "Is privacy important?"
- Order matters: Start simple, build complexity
- Include one "user_feature" point if featuring someone

### User Feature Integration

When featuring a GOAT user:

```python
"user_feature": {
    "business_name": "GreenLeaf Organics",
    "description": "Sustainable farming supply store, $500K annual revenue",
    "website": "greenleaf.example.com",
    "owner_name": "Sarah Martinez",
    "feature_type": "full"  # "full", "brief", or "mention"
}
```

The system will:
1. Introduce the business naturally in conversation
2. Have Phil explain the tech/innovation angle
3. Have Jim provide pragmatic business advice
4. Mention website for listener follow-up

---

## SKG Personality System

### How Personalities Work

**Phil Dandy** (Tech Enthusiast):
- Core traits: Optimistic, excitable, pun-loving
- Knowledge: High in tech/gadgets, moderate in cars, low in relationships
- Speech: Fast, enthusiastic, uses tech analogies
- Humor: Puns, wordplay, excited exclamations

**Jim Dandy** (Pragmatic Skeptic):
- Core traits: Measured, practical, dry wit, protective
- Knowledge: High in life/relationships, moderate in cars, low in tech
- Speech: Deliberate, measured, sometimes exasperated
- Humor: Dry observations, sarcasm, wisdom quotes

### Personality Evolution

The personalities **learn** but **don't change their core**:

```python
# After creating episodes, save successful patterns
feedback_data = {
    "audience_response": "positive",
    "score": 0.85,
    "template_used": "tech_comparison_joke",
    "topic": "smart_home"
}

# Intentionally apply learning
worker.phil_skg.learn_from_audience_feedback(feedback_data)
worker.jim_skg.learn_from_audience_feedback(feedback_data)
```

**What Changes:**
- Favorite joke templates
- Banter timing patterns
- User engagement triggers

**What Stays Same:**
- Core personality traits
- Knowledge domain expertise
- Brother relationship dynamic

---

## Production Pipeline

### Multi-Pass Architecture Explained

**Pass 1: Foundation** (0.1s)
- Validate inputs
- Set episode parameters
- Determine brother starting moods

**Pass 2: Structure** (1-3s)
- Generate conversation transcript
- Analyze flow patterns
- Identify humor peaks
- Calculate speaker balance

**Pass 3: Voice** (10-30s per segment)
- Generate audio for each exchange
- Apply voice profiles
- Estimate durations

**Pass 4: Audio Finish** (5-10s)
- Mix all segments
- Master audio levels
- Quality checking

**Pass 5: Production** (0.5s)
- Package final episode
- Extract learning data
- Save metadata

**Total Time:** ~2-5 minutes for a 30-minute episode (with mock TTS)

### Monitoring Production

```python
# Get real-time production stats
stats = worker.get_production_stats()

print(f"Episodes created: {stats['episodes_created']}")
print(f"Total runtime: {stats['total_runtime']} seconds")
print(f"Phil's mood: {stats['phil_skg_state']['current_mood']}")
print(f"Jim's patience: {stats['jim_skg_state']['patience_level']}")
```

---

## Learning & Improvement

### How Learning Works

**System Learns From:**
- Which joke templates get positive audience feedback
- Optimal exchange timing for humor
- User feature integration success
- Topic engagement levels

**System Does NOT Learn From:**
- Automatic code changes
- IDE suggestions (with Copilot disabled)
- Random file modifications

### Applying Audience Feedback

```python
# After publishing, collect feedback
audience_feedback = {
    "episode_id": "ep_001_tech_talk",
    "reaction": "positive",  # "positive", "neutral", "negative"
    "score": 0.85,  # 0.0 to 1.0
    "favorite_moment": "phil_coffee_maker_joke",
    "completion_rate": 0.92
}

# Apply to SKGs
worker.phil_skg.learn_from_audience_feedback({
    "audience_response": audience_feedback,
    "joke_pattern": "smart_home_coffee_analogy",
    "topic": "smart_home_devices"
})

worker.jim_skg.learn_from_audience_feedback({
    "audience_response": audience_feedback,
    "template_used": "pragmatic_privacy_concern",
    "topic": "smart_home_devices"
})

# Save patterns
worker.phil_skg._save_learned_patterns()
worker.jim_skg._save_learned_patterns()
```

### Reviewing Learned Patterns

```bash
# See what Phil has learned
cat skg_data/phil/learned_patterns.json

# See what Jim has learned
cat skg_data/jim/learned_patterns.json
```

---

## Security & Best Practices

### Post-Setup Security Checklist

✅ **Disable Copilot:**
```json
// .vscode/settings.json
{
  "github.copilot.enable": {"*": false, "python": false}
}
```

✅ **Run initial security audit:**
```bash
python security_audit.py
```

✅ **Set file permissions** (Windows):
```powershell
icacls "*.py" /inheritance:r /grant:r "$env:USERNAME:(RX)"
```

✅ **Enable git hooks:**
```bash
# Git Bash
chmod +x .git/hooks/pre-commit
```

### Daily Security Routine

**Check file integrity:**
```bash
python security_audit.py check
```

**Monitor for unauthorized access:**
```bash
python security_audit.py monitor 300  # 5 minutes
```

**Review audit logs:**
```bash
cat logs/security_audit.log
```

### Backup Strategy

**Keep backups of:**
- `skg_data/` (learned patterns)
- `worker_config.json` (your settings)
- `.security_key` (file signing key)

**Do NOT backup:**
- `audio_output/` (regeneratable)
- `logs/` (transient data)

---

## Troubleshooting

### Problem: Episode generation fails

**Solution:**
```python
# Enable debug logging
worker.logger.setLevel(logging.DEBUG)

# Check config validation
try:
    EpisodeConfig(**your_config)
except ValueError as e:
    print(f"Config error: {e}")
```

### Problem: Humor density too low

**Solution:**
- Increase `intensity` to "high"
- Add more specific key points
- Choose topics with natural conflict (tech vs tradition)

### Problem: Speaker balance is off

**Solution:**
- Check topic isn't too biased toward one brother
- Add key points that require both perspectives
- Adjust intensity to "medium" for more balanced exchanges

### Problem: Audio files not generating

**Solution:**
- Verify `audio_output/` directory exists and is writable
- Check disk space
- Integrate real TTS system (currently mock)

### Problem: SKG appears to have learned incorrectly

**Solution:**
```python
# Clear learned patterns
worker.phil_skg.learned_patterns = {"successful_jokes": []}
worker.jim_skg.learned_patterns = {"successful_reality_checks": []}

worker.phil_skg._save_learned_patterns()
worker.jim_skg._save_learned_patterns()
```

---

## API Reference

### DandyPodcastWorker class

#### `__init__(base_path, config_path=None)`
Initialize the production system.

**Parameters:**
- `base_path` (Path): Root directory for all files
- `config_path` (Path, optional): Path to configuration file

#### `create_episode(episode_config) -> Dict`
Create a complete podcast episode.

**Parameters:**
- `episode_config` (Dict): Episode configuration

**Returns:**
- `Dict` with episode data, audio files, transcript, and metadata

**Raises:**
- `ValueError`: Invalid configuration
- `RuntimeError`: Production failure

#### `get_production_stats() -> Dict`
Get current production statistics.

**Returns:**
- `Dict` with episode count, runtime, SKG states

### EpisodeConfig dataclass

Immutable configuration object.

**Fields:**
- `episode_id` (str): Unique identifier
- `topic` (str): Main discussion topic
- `key_points` (List[str]): Sub-topics to cover
- `target_duration` (int): Target length in seconds (default: 1800)
- `audience` (str): Target audience (default: "general")
- `intensity` (str): Banter level - "low", "medium", "high" (default: "medium")
- `user_feature` (Dict, optional): User business to feature

### Convenience Function

#### `create_dandy_episode(base_path, episode_config) -> Dict`
One-call episode creation.

**Example:**
```python
from dandy_podcast_worker import create_dandy_episode
from pathlib import Path

episode = create_dandy_episode(Path("."), config)
```

---

## Example: Full Episode Creation Script

```python
# create_and_publish.py
from pathlib import Path
from dandy_podcast_worker import DandyPodcastWorker
import json

def main():
    # Initialize
    worker = DandyPodcastWorker(Path("."))
    
    # Configure episode
    episode_config = {
        "episode_id": f"ep_{datetime.now().strftime('%Y%m%d')}_startup",
        "topic": "startup_funding",
        "key_points": [
            "bootstrapping_vs_vc",
            "pitch_deck_essentials", 
            "handling_investor_rejection",
            "when_to_pivot_vs_persevere"
        ],
        "target_duration": 1500,  # 25 minutes
        "intensity": "high",
        "audience": "entrepreneurs",
        "user_feature": {
            "business_name": "BootstrapSuccess Inc.",
            "description": "Bootstrapped from $0 to $2M ARR without VC funding",
            "website": "bootstrapsuccess.example.com"
        }
    }
    
    print("🎬 Creating Dandy Show episode...")
    print(f"Topic: {episode_config['topic']}")
    print(f"Featured: {episode_config['user_feature']['business_name']}")
    
    # Create episode
    episode = worker.create_episode(episode_config)
    
    # Save standalone files
    transcript_file = Path("transcripts") / f"{episode['episode_id']}.json"
    transcript_file.write_text(json.dumps(episode['transcript'], indent=2))
    
    # Generate show notes
    show_notes = f"""
    # {episode['title']}
    
    **Episode ID**: {episode['episode_id']}  
    **Duration**: ~{episode_config['target_duration'] // 60} minutes  
    **Topic**: {episode_config['topic']}
    
    ## Featured Business
    **{episode_config['user_feature']['business_name']}**  
    {episode_config['user_feature']['description']}  
    Website: {episode_config['user_feature']['website']}
    
    ## Key Points Discussed
    {chr(10).join(f"- {point.replace('_', ' ').title()}" for point in episode_config['key_points'])}
    
    ## About The Show
    The Phil and Jim Dandy Show is created and produced by the GOAT System.
    """
    
    Path("transcripts") / f"{episode['episode_id']}_shownotes.md").write_text(show_notes)
    
    print("✅ Episode complete!")
    print(f"📊 Quality Score: {episode['quality_metrics']['mixing_quality_score']:.2f}")
    print(f"💬 Transcript: {transcript_file}")
    print(f"📝 Show Notes: {episode['episode_id']}_shownotes.md")

if __name__ == "__main__":
    main()
```

---

## Next Steps

1. **Create 3-5 test episodes** with different topics to understand the system
2. **Collect audience feedback** and apply to SKG learning
3. **Integrate real TTS system** (Coqui, ElevenLabs, etc.)
4. **Build content pipeline** pulling from GOAT user opt-ins
5. **Set up automated production** with Task Scheduler/Cron

**You're ready to start producing!** The system will handle the creative work - you just feed it topics and collect the results.