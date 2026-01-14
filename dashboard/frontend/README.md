# Dandy Show Master Dashboard - Frontend

React-based master control interface for The Phil and Jim Dandy Show production system.

## Features

- **Real-time production monitoring** with live status updates
- **Episode configuration** with intuitive form controls
- **System health dashboard** showing SKG status and security
- **Audio waveform visualization** (mock)
- **Terminal-style interface** with broadcast aesthetics
- **Responsive design** for production environments

## Tech Stack

- **React 18** with hooks
- **Tailwind CSS** for styling
- **Lucide React** for icons
- **Vite** for development and building

## Quick Start

```bash
# Install dependencies
npm install

# Start development server
npm run dev

# Build for production
npm run build
```

## Configuration

The frontend expects the FastAPI backend to be running on `http://localhost:8000`. Configure the proxy in `vite.config.js` if needed.

## Interface Components

### Master Control Panel
- Episode configuration form
- Production status monitoring
- Progress tracking
- Error handling

### System Dashboard
- SKG personality status
- Production statistics
- Security audit results
- Health monitoring

### Live Feed
- Real-time transcript streaming
- Audio waveform visualization
- System log display

## Styling

Uses a "Midnight & Amber" broadcast aesthetic:
- Deep navy backgrounds (`#020617`)
- Amber highlights (`#f59e0b`)
- Terminal-style fonts
- Glowing animations for active elements