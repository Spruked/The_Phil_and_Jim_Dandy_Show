#!/usr/bin/env python3
"""
create_sample.py - Generate a 10-second audio sample using the podcast worker
"""

import sys
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from dandy_podcast_worker import DandyPodcastWorker, EpisodeConfig

def create_10_second_sample():
    """Create a 10-second sample episode"""

    # Initialize worker
    worker = DandyPodcastWorker(project_root)

    # Create episode config for a short sample
    config = EpisodeConfig(
        episode_id="sample_10s",
        topic="Welcome to The Dandy Show - AI Podcasting Sample",
        key_points=(
            "Introduction of hosts Phil, Jim, and Bryan",
            "Discussion of AI in podcasting",
            "Future of content creation"
        ),
        target_duration=10,  # 10 seconds
        intensity="medium"
    )

    try:
        # Create the episode
        result = worker.create_episode(config.__dict__)
        print("Episode created successfully!")
        print(f"Audio file: {result.get('audio_file', 'N/A')}")
        return result
    except Exception as e:
        print(f"Failed to create episode: {e}")
        return None

if __name__ == "__main__":
    result = create_10_second_sample()
    if result:
        print("Sample episode created!")
    else:
        print("Failed to create sample")