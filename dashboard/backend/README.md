# Dandy Show Master Dashboard - Backend

FastAPI backend that wraps the Dandy Podcast Worker for web-based episode production.

## Features

- **RESTful API** for episode production
- **Background job processing** for long-running tasks
- **Real-time status updates** via polling
- **Security audit integration**
- **Audio file serving**
- **Episode library management**

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run the server
python main.py

# Or with uvicorn
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## API Endpoints

### Production
- `POST /produce` - Start episode production
- `GET /jobs` - List all jobs
- `GET /jobs/{job_id}` - Get job status

### System
- `GET /stats` - System statistics
- `GET /health` - Health check
- `GET /security` - Security audit

### Content
- `GET /library` - Episode library
- `GET /audio/{filename}` - Serve audio files

## Configuration

The backend automatically detects the Dandy Show system in the parent directory (`../../`). Make sure the Dandy Show files are properly set up before running the dashboard.