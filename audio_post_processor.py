#!/usr/bin/env python3
"""
Professional Two-Pass FFmpeg Audio Post-Processing for Dandy Show Episodes
Broadcast-ready podcast audio processing with loudness normalization and voice-specific dynamics
"""

import subprocess
import os
import sys
import json
import tempfile
import logging
from pathlib import Path
from typing import Dict, Any, Optional, List
from dataclasses import dataclass

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

@dataclass
class AudioSegmentMetadata:
    """Metadata for audio segments"""
    audio_file: str
    speaker: str
    start_time: float
    duration: float

class FFmpegPostProcessor:
    """Professional two-pass audio post-processing for broadcast-ready podcasts"""

    def __init__(self, base_path: Path, logger: Optional[logging.Logger] = None):
        self.base_path = Path(base_path)
        self.logger = logger or logging.getLogger("FFmpegPostProcessor")
        self.loudnorm_params = {}

        # Podcast standards (EBU R128 / Apple Podcasts specs)
        self.target_loudness = {
            "I": -16,      # Integrated loudness LUFS (-16 stereo, -19 mono)
            "TP": -1.5,    # True peak dBTP
            "LRA": 11,     # Loudness range LU
        }

    def process_episode(self, input_file: Path, output_file: Path,
                       voice_profile: str = "standard") -> Dict[str, Any]:
        """
        Two-pass professional audio processing pipeline:
        Pass 1: Spectral cleanup + noise reduction + loudness analysis
        Pass 2: Dynamics + loudness normalization + final shaping
        """

        input_path = Path(input_file).resolve()
        output_path = Path(output_file).resolve()

        if not input_path.exists():
            raise FileNotFoundError(f"Input file not found: {input_path}")

        # Create temp directory for intermediate files
        with tempfile.TemporaryDirectory(dir=self.base_path) as temp_dir:
            temp_path = Path(temp_dir)

            # === PASS 1: Analysis & Spectral Cleanup ===
            self.logger.info("FFmpeg Pass 1: Spectral cleanup & loudness analysis")

            pass1_output = temp_path / "pass1_cleaned.wav"
            analysis_data = self._pass1_analysis_and_cleanup(
                input_path, pass1_output
            )

            # Extract measured loudness for pass 2
            measured = analysis_data.get("input_i", -23.0)  # Input integrated
            measured_tp = analysis_data.get("input_tp", -1.0)  # Input true peak
            measured_lra = analysis_data.get("input_lra", 7.0)  # Loudness range
            measured_thresh = analysis_data.get("input_thresh", -34.0)
            target_offset = analysis_data.get("target_offset", 0.0)

            self.logger.info(
                f"Measured: {measured} LUFS, Peak: {measured_tp} dBTP, "
                f"Range: {measured_lra} LU"
            )

            # === PASS 2: Dynamics & Normalization ===
            self.logger.info("FFmpeg Pass 2: Dynamics processing & loudness normalization")

            self._pass2_dynamics_and_normalize(
                input_file=pass1_output,
                output_file=output_path,
                measured_loudness=measured,
                measured_peak=measured_tp,
                measured_lra=measured_lra,
                measured_thresh=measured_thresh,
                target_offset=target_offset,
                voice_profile=voice_profile
            )

            # Verify output meets specs
            verification = self._verify_loudness(output_path)

            return {
                "input_file": str(input_path),
                "output_file": str(output_path),
                "measured_loudness": measured,
                "final_loudness": verification.get("input_i"),
                "true_peak": verification.get("input_tp"),
                "loudness_range": verification.get("input_lra"),
                "compliant": self._check_compliance(verification),
                "processing_chain": "two_pass_ffmpeg"
            }

    def _pass1_analysis_and_cleanup(self, input_file: Path, output_file: Path) -> Dict[str, Any]:
        """
        Pass 1:
        - afftdn (FFT denoising) for broadband noise
        - highpass=80 (remove rumble/plosives)
        - lowpass=8000 (band limit for voice clarity)
        - loudnorm=print_format=json (measure only, don't normalize yet)
        """

        # Construct filter chain for Pass 1
        # Order matters: cleanup first, then measure
        filters = [
            # Highpass filter: remove sub-80Hz rumble, mic handling noise
            "highpass=f=80:poles=2",

            # Lowpass filter: band limit to 8kHz (radio voice, reduces hiss)
            "lowpass=f=8000:poles=2",

            # FFT Denoiser: adaptive noise reduction (afftdn)
            # nr=15 (noise reduction amount, 0-100), nf=-25 (noise floor)
            "afftdn=nr=15:nf=-25:bn=1",

            # Optional: Gate to kill silence noise floor
            "agate=threshold=-35dB:ratio=1:attack=10:release=100",

            # Loudness analysis (measure only, dual mono detection)
            f"loudnorm=I={self.target_loudness['I']}:"
            f"TP={self.target_loudness['TP']}:"
            f"LRA={self.target_loudness['LRA']}:"
            "print_format=json:linear=true:"
            "dual_mono=true"
        ]

        filter_chain = ",".join(filters)

        cmd = [
            'ffmpeg', '-y',
            '-i', str(input_file),
            '-af', filter_chain,
            '-ar', '44100',  # Ensure standard sample rate
            '-ac', '2',      # Stereo output (dual mono for podcasting)
            '-c:a', 'pcm_s24le',  # 24-bit intermediate for headroom
            str(output_file)
        ]

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300
            )

            # Parse loudnorm JSON output from stderr (FFmpeg prints it there)
            loudnorm_data = self._parse_loudnorm_output(result.stderr)

            if result.returncode != 0:
                error_msg = result.stderr[-500:] if len(result.stderr) > 500 else result.stderr
                raise RuntimeError(f"FFmpeg Pass 1 failed: {error_msg}")

            return loudnorm_data

        except subprocess.TimeoutExpired:
            raise RuntimeError("FFmpeg Pass 1 timeout after 5 minutes")
        except Exception as e:
            self.logger.error(f"Pass 1 error: {e}")
            raise

    def _pass2_dynamics_and_normalize(self, input_file: Path, output_file: Path,
                                     measured_loudness: float, measured_peak: float,
                                     measured_lra: float, measured_thresh: float,
                                     target_offset: float, voice_profile: str):
        """
        Pass 2:
        - dynaudnorm (dynamic normalization, scene by scene)
        - compand (compression/expansion for punch)
        - loudnorm with measured values (final normalization)
        """

        # Build loudnorm filter with measured values for accuracy
        # This prevents pumping and ensures true peak limiting
        loudnorm_filter = (
            f"loudnorm=I={self.target_loudness['I']}:"
            f"TP={self.target_loudness['TP']}:"
            f"LRA={self.target_loudness['LRA']}:"
            f"measured_I={measured_loudness}:"
            f"measured_TP={measured_peak}:"
            f"measured_LRA={measured_lra}:"
            f"measured_thresh={measured_thresh}:"
            f"offset={target_offset}:"
            "linear=true:"
            "dual_mono=true"
        )

        # Voice-specific dynamics profiles
        if "phil" in voice_profile.lower():
            # Phil: More compression for energetic, fast speech
            compand_settings = "compand=attacks=0.1:decays=0.3:points=-70/-70|-40/-30|-20/-15|0/-10:soft-knee=3:gain=2"
        elif "jim" in voice_profile.lower():
            # Jim: Gentler compression for measured, deliberate speech
            compand_settings = "compand=attacks=0.3:decays=0.8:points=-70/-70|-50/-45|-30/-25|0/-12:soft-knee=6:gain=0"
        else:
            # Standard podcast compression
            compand_settings = "compand=attacks=0.2:decays=0.5:points=-70/-70|-40/-35|-20/-15|0/-12:soft-knee=3"

        filters = [
            # Dynamic audio normalization (smooths levels before final limiting)
            # f=100 (frame length), g=15 (max gain), p=0.95 (target peak)
            "dynaudnorm=f=100:g=15:p=0.95:m=10:s=20",

            # Compression/expansion for punch and consistency
            compand_settings,

            # Final loudness normalization with measured values
            loudnorm_filter,

            # Optional: High shelf boost for air/presence (2kHz+)
            "treble=gain=2:f=3000:width_type=h:width=2000"
        ]

        filter_chain = ",".join(filters)

        cmd = [
            'ffmpeg', '-y',
            '-i', str(input_file),
            '-af', filter_chain,
            '-ar', '44100',
            '-ac', '2',
            '-c:a', 'libmp3lame',
            '-q:a', '2',  # High quality MP3 (~256kbps)
            '-id3v2_version', '3',
            str(output_file)
        ]

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300
            )

            if result.returncode != 0:
                error_msg = result.stderr[-500:] if len(result.stderr) > 500 else result.stderr
                raise RuntimeError(f"FFmpeg Pass 2 failed: {error_msg}")

        except subprocess.TimeoutExpired:
            raise RuntimeError("FFmpeg Pass 2 timeout after 5 minutes")

    def _parse_loudnorm_output(self, ffmpeg_stderr: str) -> Dict[str, float]:
        """Parse loudnorm JSON output from FFmpeg stderr"""
        try:
            # Find JSON block in stderr
            lines = ffmpeg_stderr.strip().split('\n')
            json_lines = []
            in_json = False

            for line in lines:
                if line.strip().startswith('{'):
                    in_json = True
                if in_json:
                    json_lines.append(line)
                if line.strip().startswith('}') and in_json:
                    break

            if json_lines:
                json_str = '\n'.join(json_lines)
                data = json.loads(json_str)

                # Convert string values to float
                return {
                    "input_i": float(data.get("input_i", -23.0)),
                    "input_tp": float(data.get("input_tp", -1.0)),
                    "input_lra": float(data.get("input_lra", 7.0)),
                    "input_thresh": float(data.get("input_thresh", -34.0)),
                    "target_offset": float(data.get("target_offset", 0.0)),
                    "normalization_type": data.get("normalization_type", "dynamic")
                }
            else:
                self.logger.warning("Could not parse loudnorm JSON, using defaults")
                return {}

        except (json.JSONDecodeError, ValueError) as e:
            self.logger.warning(f"Loudnorm parse error: {e}")
            return {}

    def _verify_loudness(self, file_path: Path) -> Dict[str, float]:
        """Verify final loudness specs using loudnorm in analysis mode only"""
        cmd = [
            'ffmpeg',
            '-i', str(file_path),
            '-af', f"loudnorm=I={self.target_loudness['I']}:TP={self.target_loudness['TP']}:LRA={self.target_loudness['LRA']}:print_format=json",
            '-f', 'null', '-'
        ]

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            return self._parse_loudnorm_output(result.stderr)
        except Exception as e:
            self.logger.warning(f"Loudness verification failed: {e}")
            return {}

    def _check_compliance(self, measurements: Dict) -> bool:
        """Check if output meets podcast loudness standards"""
        if not measurements:
            return False

        integrated = measurements.get("input_i", -99)
        true_peak = measurements.get("input_tp", 0)
        lra = measurements.get("input_lra", 20)

        # Check tolerances (±1 LUFS for integrated, strict true peak)
        integrated_ok = -17.0 <= integrated <= -15.0
        peak_ok = true_peak <= -1.0  # Allow slight overshoot to -1.0
        lra_ok = 8 <= lra <= 14  # Reasonable range for speech

        return integrated_ok and peak_ok and lra_ok

def main():
    """Command-line interface for testing the post-processor"""
    import argparse

    parser = argparse.ArgumentParser(description="Professional two-pass audio post-processing for Dandy Show episodes")
    parser.add_argument("input_file", help="Input audio file path")
    parser.add_argument("-o", "--output", help="Output file path (optional)")
    parser.add_argument("-v", "--voice-profile", default="standard",
                       choices=["standard", "phil", "jim"],
                       help="Voice profile for dynamics processing")
    parser.add_argument("--verbose", action="store_true", help="Verbose logging")

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    try:
        processor = FFmpegPostProcessor(Path.cwd())

        output_file = args.output
        if not output_file:
            input_path = Path(args.input_file)
            output_file = str(input_path.parent / f"{input_path.stem}_processed.mp3")

        result = processor.process_episode(
            input_file=Path(args.input_file),
            output_file=Path(output_file),
            voice_profile=args.voice_profile
        )

        print("\n✅ Professional audio post-processing completed!")
        print(f"Input:  {result['input_file']}")
        print(f"Output: {result['output_file']}")
        print(f"Voice Profile: {args.voice_profile}")
        print(f"Measured Loudness: {result['measured_loudness']:.1f} LUFS")
        print(f"Final Loudness: {result['final_loudness']:.1f} LUFS")
        print(f"True Peak: {result['true_peak']:.1f} dBTP")
        print(f"Loudness Range: {result['loudness_range']:.1f} LU")
        print(f"Standards Compliant: {'✅ Yes' if result['compliant'] else '❌ No'}")

        print("\n🎵 Processing applied:")
        print("  • High-frequency noise reduction (FFT denoising)")
        print("  • Low-frequency rumble removal (80Hz highpass)")
        print("  • Voice band limiting (8kHz lowpass)")
        print("  • Dynamic audio normalization")
        print("  • Voice-specific compression")
        print("  • EBU R128 loudness normalization")
        print("  • Presence enhancement")

    except Exception as e:
        logger.error(f"Audio post-processing failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()