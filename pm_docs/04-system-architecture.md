# System Architecture Document

## 1. Executive Summary
The Vision-Enabled Retail Analytics platform is designed as a highly modular, decoupled SaaS system. It separates heavy, stateful computer vision workloads from lightweight, stateless web API services, enabling independent scaling and clear separation of concerns.

## 2. High-Level Architecture Diagram
*(Conceptual)*

```text
[ Camera/Video Sources ] 
          │ (MP4 / WebRTC / RTMP)
          ▼
┌─────────────────────────────────┐
│     Vision Processing Layer     │ (Python / PyTorch)
│  ┌─────────┐   ┌────────────┐   │
│  │ YOLOv8  │ ─►│ ByteTrack  │   │
│  └─────────┘   └────────────┘   │
│         │             │         │
│         ▼             ▼         │
│  ┌─────────┐   ┌────────────┐   │
│  │  OSNet  │ ─►│ Token Map  │   │
│  └─────────┘   └────────────┘   │
└─────────────────────────────────┘
          │ (JSON Spatial Events)
          ▼
┌─────────────────────────────────┐
│     Backend Analytics Layer     │ (Node.js/Python API)
│  ┌─────────┐   ┌────────────┐   │
│  │ Session │   │ Zone Engine│   │
│  └─────────┘   └────────────┘   │
│         │             │         │
│         ▼             ▼         │
│  ┌─────────┐   ┌────────────┐   │
│  │  Dwell  │◄─►│ ML Cluster │   │
│  └─────────┘   └────────────┘   │
└─────────────────────────────────┘
          │ (REST APIs)
          ▼
┌─────────────────────────────────┐
│        Supabase Postgres        │ (Storage & Auth)
└─────────────────────────────────┘
          │ (GraphQL/REST)
          ▼
┌─────────────────────────────────┐
│     Next.js Dashboard App       │ (Vercel / React)
└─────────────────────────────────┘
```

## 3. Layer Definitions

### 3.1 Vision Processing Layer
**Purpose:** Ingest raw video pixels, detect humans, track them across frames, and uniquely identify them over time using appearance embeddings.
**Key Components:**
- **Ingestion Module:** Extracts frames from video files or local webcams, normalizing to target FPS.
- **Detector (YOLOv8):** Generates bounding boxes `[x1, y1, x2, y2, confidence]` for the class "person".
- **Tracker (ByteTrack):** Links bounding boxes temporally to produce a short-lived `track_id`.
- **Re-ID (OSNet):** Generates a dense vector embedding (e.g., 512-d) of the person's appearance.
- **Token Mapping Engine:** Compare new embeddings against historical `session_tokens` using cosine similarity. If similarity > threshold, map `track_id` -> existing `session_token`. Else, create new `session_token`.

### 3.2 Backend Analytics Layer
**Purpose:** Convert raw tracking data into business insights (sessions, zones, dwell times).
**Key Components:**
- **Session Engine:** Manages `session_start` and `session_end` logic per token.
- **Zone Engine:** Checks if a person's bounding box centroid `[ (x1+x2)/2, (y1+y2)/2 ]` intersects with predefined zone polygons.
- **Dwell Computation Engine:** Calculates total seconds spent inside a zone per session.
- **ML Engine:** Periodically runs K-Means clustering across aggregated session features.

### 3.3 Database Layer (Supabase)
**Purpose:** Store clean, structured analytics data reliably.
**Technology:** PostgreSQL configured with Supabase. Provides built-in Row-Level Security (RLS) and auth.
**Key Entities:** `sessions`, `zone_events`, `dwell_times`, `ml_clusters`, `cameras_zones`.

### 3.4 Frontend Dashboard
**Purpose:** Render the insights to end-users intuitively.
**Technology:** Next.js (App Router), TypeScript, Tailwind CSS, Recharts/Chart.js.

## 4. Scalability & Deployment
- The **Vision Layer** is computationally heavy (GPU dependent). It should be run on dedicated local machines (for MVP) or GPU-backed cloud instances (e.g., AWS g4dn), totally decoupled from the API layer.
- The **API/Analytics Layer** is stateless and lightweight, easily scaled horizontally via Docker/K8s or App Runner.
- **Communication:** Communication between the Vision Layer and the API Layer happens via structured JSON payloads (via standard REST POST).

## 5. Security Architecture
- **No Video Storage:** High-resolution video and faces are processed in-memory and discarded. Only numeric bounding boxes and abstract embeddings are sent to the database.
- **Authentication:** Supabase Auth for managing login sessions on the dashboard.
- **Tenant Separation:** All database requests are scoped by a `store_id` to prevent cross-account data leakage.
