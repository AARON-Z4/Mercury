# Vision-Enabled Architecture Document

## 1. Architectural Style
The system follows a modular SaaS architecture augmented with a Computer Vision Perception Layer. The architecture separates perception, analytics, ML computation, and presentation layers.

---
## 2. Layered Architecture

### Camera / Input Layer
Responsibilities:
- Video stream ingestion
- Frame extraction

---
### Vision Processing Layer
Components:
- YOLOv8 (Detection)
- ByteTrack (Tracking)
- OSNet (Re-ID)
- Token Mapping Engine

Responsibilities:
- Person detection
- Identity tracking
- Identity recovery

---
### Backend Analytics Layer
Responsibilities:
- Session lifecycle management
- Zone mapping
- Dwell-time computation
- KPI aggregation
- ML orchestration

---
### Database Layer
Technology: Supabase PostgreSQL
Responsibilities:
- Persistent storage
- Analytical queries
- Feature tables/views

---
### ML Layer
Responsibilities:
- Feature engineering
- Clustering/prediction models
- Insight generation

---
### Frontend Layer
Technology: Next.js + TypeScript + Tailwind
Responsibilities:
- Dashboard rendering
- Analytics visualization
- Session exploration

---
## 3. Data Flow
Camera Feed → Vision Processing → Token Mapping → Zone Mapping → Analytics Engines → ML Engine → Database → APIs → Frontend Dashboard

---
## 4. Scalability Design
- Stateless backend services
- Database query optimization
- ML processing decoupled from request cycle

---
## 5. Extensibility
Architecture supports future integration of:
- Multi-camera systems
- IoT sensors
- POS systems
- Real-time streaming pipelines

