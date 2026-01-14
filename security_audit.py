#!/usr/bin/env python3
"""
Security Audit Script for The Dandy Show
Performs basic security checks on the system.
"""

import sys
import os
from pathlib import Path
import hashlib

def check_file_integrity():
    """Check integrity of critical files"""
    critical_files = [
        'dandy_podcast_worker.py',
        'dashboard/backend/main.py',
        'dashboard/frontend/src/App.jsx'
    ]

    issues = []
    for file_path in critical_files:
        if not Path(file_path).exists():
            issues.append(f"Critical file missing: {file_path}")
        else:
            # Basic check - file is not empty
            if os.path.getsize(file_path) == 0:
                issues.append(f"Critical file is empty: {file_path}")

    return issues

def check_permissions():
    """Check file permissions"""
    issues = []
    # Check if audio_output directory is writable
    audio_dir = Path('audio_output')
    if audio_dir.exists():
        if not os.access(audio_dir, os.W_OK):
            issues.append("Audio output directory not writable")
    else:
        issues.append("Audio output directory does not exist")

    return issues

def check_environment():
    """Check environment variables and dependencies"""
    issues = []

    # Check if Python virtual environment is active
    if 'VIRTUAL_ENV' not in os.environ:
        issues.append("Python virtual environment not activated")

    # Check for required directories
    required_dirs = ['episodes', 'audio', 'logs']
    for dir_name in required_dirs:
        if not Path(dir_name).exists():
            issues.append(f"Required directory missing: {dir_name}")

    return issues

def main():
    if len(sys.argv) < 2:
        print("Usage: python security_audit.py check")
        sys.exit(1)

    command = sys.argv[1]

    if command == "check":
        print("Running security audit...")

        all_issues = []
        all_issues.extend(check_file_integrity())
        all_issues.extend(check_permissions())
        all_issues.extend(check_environment())

        if all_issues:
            print("Security issues found:")
            for issue in all_issues:
                print(f"  - {issue}")
            print(f"\nTotal issues: {len(all_issues)}")
            sys.exit(1)  # Non-zero exit code indicates failure
        else:
            print("All security checks passed.")
            sys.exit(0)  # Zero exit code indicates success

    else:
        print(f"Unknown command: {command}")
        sys.exit(1)

if __name__ == "__main__":
    main()