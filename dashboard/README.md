# Dandy Show Master Dashboard

Complete web-based control interface for The Phil and Jim Dandy Show automated podcast production system.

## 🏗️ Architecture

```
dandy-master-suite/
├── backend/          # FastAPI server
├── frontend/         # React dashboard
├── dandy_show/       # Core production system (mounted)
├── docker-compose.yml
└── nginx.conf        # Production proxy
```

## 🚀 Quick Start

### Development Mode

1. **Start the backend:**
   ```bash
   cd backend
   pip install -r requirements.txt
   python main.py
   ```

2. **Start the frontend:**
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

3. **Open your browser:**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/docs

### Docker Mode

```bash
# Development with hot reload
docker-compose up

# Production build
docker-compose --profile production up
```

## 🎨 Interface Features

### Master Control Panel
- **Episode Configuration**: Topic, key points, intensity, duration
- **Real-time Progress**: Live production status with progress bars
- **Background Processing**: Non-blocking episode generation

### System Dashboard
- **SKG Status**: Phil and Jim personality states
- **Production Stats**: Episode counts, system health
- **Security Audit**: File integrity monitoring
- **Health Checks**: System diagnostics

### Live Production Feed
- **Transcript Streaming**: Real-time banter generation
- **Audio Visualization**: Waveform display (mock)
- **System Logs**: Terminal-style status updates

## 🎯 Key Endpoints

### Production
- `POST /produce` - Generate new episode
- `GET /jobs/{id}` - Track production status
- `GET /library` - Browse episode library

### System
- `GET /stats` - Production statistics
- `GET /health` - System health check
- `GET /security` - Security audit results

## 🔧 Configuration

### Backend
- Automatically detects Dandy Show in parent directory
- Configurable via environment variables
- CORS enabled for React development

### Frontend
- Vite development server with hot reload
- Tailwind CSS with custom broadcast theme
- API proxy configuration for seamless development

## 🎨 Design System

**"Midnight & Amber" Broadcast Aesthetic:**
- Deep navy backgrounds (`#020617`)
- Amber accent color (`#f59e0b`)
- Terminal-style monospace fonts
- Glowing animations for active states
- Grid-based responsive layout

## 📊 Production Workflow

1. **Configure Episode** in the left panel
2. **Click "Generate Episode"** to start production
3. **Monitor Progress** in real-time
4. **View Results** in the live feed
5. **Access Files** via the episode library

## 🔒 Security Integration

- **File Integrity**: Automatic security audits
- **Access Control**: API authentication ready
- **Audit Logging**: Comprehensive system logs
- **Health Monitoring**: Real-time system status

## 🚀 Deployment

### Development
```bash
# Backend
cd backend && python main.py

# Frontend
cd frontend && npm run dev
```

### Production
```bash
# Build and deploy with Docker
docker-compose --profile production up -d

# Or manual deployment
cd frontend && npm run build
# Serve dist/ with nginx, run backend with gunicorn
```

## 📝 API Documentation

Full OpenAPI documentation available at `/docs` when the backend is running.

## 🤝 Integration

The dashboard seamlessly integrates with your existing Dandy Show system:
- No changes needed to core production logic
- All existing scripts and workflows preserved
- Web interface as an additional control layer