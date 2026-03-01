# Vision-Enabled MVP Technical Documentation

## 1. Objective
The MVP implements a vision-driven Retail Analytics SaaS platform that processes camera/video input to analyze customer presence, movement patterns, zone interactions, dwell time, and behavioral insights using computer vision and machine learning.

---
## 2. MVP Scope
Included:
- Camera/video stream ingestion
- Person detection
- Multi-object tracking
- Person re-identification (Re-ID)
- Session token mapping
- Zone interaction modeling
- Dwell-time computation
- Analytics aggregation
- Machine learning clustering
- REST API layer
- SaaS-style frontend dashboard

Excluded:
- Multi-camera deployments
- POS integrations
- Edge hardware optimizations

---
## 3. Core Vision Pipeline

### Camera Input Layer
Responsibilities:
- Video stream ingestion (webcam/video file)
- Frame extraction
- FPS normalization

---
### Person Detection
Model: YOLOv8
Responsibilities:
- Detect human bounding boxes
- Output confidence scores

---
### Multi-Object Tracking
Model: ByteTrack
Responsibilities:
- Maintain short-term Track IDs
- Handle brief occlusions

---
### Person Re-Identification (Re-ID)
Model: OSNet
Responsibilities:
- Generate appearance embeddings
- Enable identity recovery after tracking loss

---
### Token Mapping Engine
Responsibilities:
- Map Track IDs to persistent session tokens
- Recover tokens using embedding similarity

---
## 4. Analytics Engines

### Session Engine
- Session lifecycle management
- Duration computation

### Zone Engine
- Map bounding box centroids to zones
- Generate ordered ZoneEvents

### Dwell Engine
- Compute dwell_time per zone

### Analytics Engine
- Aggregate KPIs

### ML Engine
- Behavioral clustering (KMeans MVP)

---
## 5. Data Flow
Camera Feed → Detection → Tracking → Re-ID → Token Mapping → Zone Mapping → Dwell Computation → Analytics → ML → Database

---
## 6. APIs Implemented
- POST /simulation/run (fallback/testing)
- POST /vision/run
- GET /analytics/summary
- GET /analytics/zones
- GET /sessions
- GET /sessions/{id}
- GET /ml/clusters

---
## 7. Known Limitations
- Single-camera identity persistence is probabilistic
- Occlusion and lighting variations affect accuracy
- Long-term Re-ID may degrade

---
## 8. Future Enhancements
- Multi-camera Re-ID
- Prediction models
- Real-time streaming optimization

