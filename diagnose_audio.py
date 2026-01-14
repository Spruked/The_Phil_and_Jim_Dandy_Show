# diagnose_audio.py - Test audio generation
from pathlib import Path
from dandy_podcast_worker import DandyPodcastWorker
import subprocess

def test_audio_pipeline():
    """Comprehensive test of audio generation pipeline"""

    print("🎤 AUDIO PIPELINE DIAGNOSTIC")
    print("=" * 50)

    # Initialize worker
    worker = DandyPodcastWorker(Path("."))

    # Test text samples
    test_samples = [
        ("phil_voice", "Hello, this is Phil testing the audio system!", {"enthusiasm": 8}),
        ("jim_voice", "And this is Jim, testing the audio as well.", {"pragmatism": 7}),
        ("guest_voice", "I'm a guest speaker testing the audio pipeline.", {})
    ]

    results = []

    for voice_profile, text, emotion in test_samples:
        print(f"\nTesting: {voice_profile}")
        print(f"Text: {text[:50]}...")

        try:
            # Try to generate audio
            audio_path = worker._generate_voice_audio(
                text=text,
                voice_profile=voice_profile,
                emotional_state=emotion,
                exchange_index=0,
                episode_id="test_audio"
            )

            # Check if file exists and is playable
            if Path(audio_path).exists():
                file_size = Path(audio_path).stat().st_size

                # Try to verify it's valid MP3
                try:
                    result = subprocess.run(
                        ['ffprobe', '-v', 'error', '-show_format', audio_path],
                        capture_output=True,
                        text=True,
                        timeout=5
                    )

                    if result.returncode == 0:
                        print(f"✅ VALID MP3: {audio_path}")
                        print(f"   Size: {file_size} bytes")
                        print(f"   Format: Valid")
                        results.append((voice_profile, "SUCCESS"))
                    else:
                        print(f"❌ INVALID: {audio_path}")
                        print(f"   ffprobe error: {result.stderr}")
                        results.append((voice_profile, "INVALID"))

                except Exception as e:
                    print(f"⚠️  Could not validate: {e}")
                    print(f"   File exists: {audio_path} ({file_size} bytes)")
                    results.append((voice_profile, "UNKNOWN"))

            else:
                print(f"❌ FILE NOT CREATED: {audio_path}")
                results.append((voice_profile, "MISSING"))

        except Exception as e:
            print(f"❌ GENERATION FAILED: {e}")
            results.append((voice_profile, "ERROR"))

    # Summary
    print("\n" + "=" * 50)
    print("SUMMARY:")

    success_count = sum(1 for _, status in results if status == "SUCCESS")
    total_count = len(results)

    for voice, status in results:
        print(f"  {voice}: {status}")

    print(f"\nSuccess Rate: {success_count}/{total_count} ({success_count/total_count*100:.1f}%)")

    if success_count == total_count:
        print("\n🎉 All audio tests PASSED! System is ready.")
    else:
        print("\n⚠️  Some tests failed. Check logs/audio_output/ for details.")

    return success_count == total_count

if __name__ == "__main__":
    test_audio_pipeline()