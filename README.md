# 🚦 AI-Driven Multi-Agent Traffic Incident Detection System

An end-to-end AI-powered traffic monitoring platform that processes video footage (CCTV, drone, dashcam) and automatically detects accidents, collisions, and abnormal traffic behavior in real time.

## Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                      INPUT LAYER                                  │
│   📹 RTSP Stream  │  🎬 Video Upload  │  📷 Webcam              │
└─────────┬─────────────────┬────────────────┬─────────────────────┘
          │                 │                │
          ▼                 ▼                ▼
┌──────────────────────────────────────────────────────────────────┐
│                  VIDEO PROCESSOR (OpenCV)                         │
│   Frame Extraction → Resize → FPS Control                        │
└─────────────────────────┬────────────────────────────────────────┘
                          │
                          ▼
┌──────────────────────────────────────────────────────────────────┐
│               DETECTION AGENT (YOLOv8 + ByteTrack)               │
│   Object Detection → Multi-Object Tracking → Accident Detection  │
└─────────────────────────┬────────────────────────────────────────┘
                          │ Events
                          ▼
┌──────────────────────────────────────────────────────────────────┐
│                     EVENT BUS (asyncio)                           │
│   ┌─────────────┐ ┌──────────────┐ ┌────────────┐ ┌───────────┐│
│   │Classification│ │  Severity    │ │   Alert    │ │ Rerouting ││
│   │   Agent      │ │   Agent      │ │   Agent    │ │   Agent   ││
│   └─────────────┘ └──────────────┘ └────────────┘ └───────────┘│
└─────────────────────────┬────────────────────────────────────────┘
                          │
              ┌───────────┴────────────┐
              ▼                        ▼
┌──────────────────┐      ┌──────────────────────┐
│  💾 SQLite/Postgres │      │  🖥️ React Dashboard  │
│   (Incidents DB)   │      │  (WebSocket + REST)   │
└──────────────────┘      └──────────────────────┘
```

## Features

- **🎯 Real-time Detection**: YOLOv8 object detection for vehicles, pedestrians, and cyclists
- **📊 Multi-Object Tracking**: ByteTrack-inspired tracker with trajectory analysis
- **🚨 Accident Detection**: Collision, sudden stops, abnormal trajectories, congestion
- **🤖 Multi-Agent System**: 5 specialized agents communicating via event bus
- **📈 Dashboard**: Real-time statistics, charts, and alert feed
- **📹 Live Monitoring**: Upload videos or connect RTSP/webcam streams
- **📋 Incident Management**: Full CRUD with filtering, sorting, pagination
- **📄 PDF Reports**: Downloadable incident reports
- **🔌 WebSocket**: Real-time event streaming to dashboard
- **🐳 Docker**: One-command deployment

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- (Optional) CUDA-capable GPU for real-time inference

### Backend Setup

```bash
cd backend
pip install -r requirements.txt
python main.py
```

The API will be available at `http://localhost:8000` with Swagger docs at `/docs`.

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Dashboard available at `http://localhost:5173`.

### Docker Deployment

```bash
cd docker
docker-compose up --build
```

Access at `http://localhost` (frontend) and `http://localhost:8000` (API).

## Tech Stack

| Component | Technology |
|-----------|-----------|
| AI Model | YOLOv8 (Ultralytics) |
| Tracking | ByteTrack-inspired IoU tracker |
| Backend | FastAPI + Python 3.11 |
| Frontend | React + Vite + Recharts |
| Database | SQLite (dev) / PostgreSQL (prod) |
| CV Engine | OpenCV |
| WebSocket | FastAPI native |
| PDF Reports | ReportLab |
| Deployment | Docker + Docker Compose |

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/video/upload` | Upload video for processing |
| POST | `/api/video/stream` | Start RTSP/webcam stream |
| GET | `/api/video/sources` | List active sources |
| GET | `/api/incidents` | List incidents (paginated) |
| GET | `/api/incidents/stats` | Aggregate statistics |
| PATCH | `/api/incidents/{id}` | Update incident status |
| GET | `/api/dashboard/summary` | Dashboard summary |
| GET | `/api/dashboard/severity-distribution` | Severity chart data |
| GET | `/api/dashboard/timeline` | Incident timeline |
| GET | `/api/reports/generate/{id}` | Generate PDF report |
| WS | `/ws/events` | Real-time event stream |
| WS | `/ws/video/{id}` | Live annotated video |

## Multi-Agent Architecture

| Agent | Role | Subscribes To | Publishes |
|-------|------|---------------|-----------|
| Detection | YOLOv8 + Tracking + Anomaly | FRAME_READY | DETECTION_COMPLETE, TRACKING_UPDATE, INCIDENT_DETECTED |
| Classification | Incident type classification | INCIDENT_DETECTED | INCIDENT_CLASSIFIED |
| Severity | Severity scoring (0-100) | INCIDENT_CLASSIFIED | SEVERITY_ASSESSED |
| Alert | Rate-limited alert dispatch | SEVERITY_ASSESSED | ALERT_DISPATCHED |
| Rerouting | Traffic management suggestions | SEVERITY_ASSESSED | REROUTE_SUGGESTED |

## Incident Types

- Accident (head-on, rear-end, side-impact, multi-vehicle)
- Vehicle breakdown
- Congestion
- Pedestrian incident
- Wrong way driving
- Fire

## Severity Levels

| Level | Score | Description |
|-------|-------|-------------|
| Low | 0-30 | Minor incident, minimal disruption |
| Medium | 30-50 | Moderate incident, some lane impact |
| High | 50-70 | Serious incident, emergency response needed |
| Critical | 70-100 | Major incident, full emergency response |

## License

MIT
