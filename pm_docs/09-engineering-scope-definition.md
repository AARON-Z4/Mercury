# Engineering Scope Definition

## 1. Project Boundaries
The MVP requires the construction of a fully functional Computer Vision pipeline integrated with a Cloud Dashboard for visualizing analytics. The primary development spans approximately 8 weeks. 

## 2. In-Scope Deliverables

### Vision & AI Operations (Python)
- Develop `vision-engine` CLI package.
- Integration of state-of-the-art models:
  - Detection: YOLOv8.
  - Tracking: ByteTrack.
  - Re-Identification: OSNet (TorchReID).
- In-memory event parsing logic (centroid calculation, polygon intersection).
- Token persistence logic mapping frame events to API payloads.

### API & Data Processing (Node/Next/Supabase)
- Database schema and secure queries using Supabase Postgres and RLS.
- Aggregation engine to calculate total dwell time per zone and compute KPIs over a date range.
- Periodic behavioral clustering using K-Means (can be run via cron/edge function).

### Frontend Dashboard (Next.js/React)
- Authentication and Login flow (Admin / User).
- **Dashboard Overview:** High-level KPIs (count, average dwell, top zone).
- **Zone Deep-Dive:** Interactive views showing dwell time histograms.
- **Session Trajectory:** List/Table of visitor traces indicating zone sequence and duration.
- **ML Insights View:** Visual plotting of K-Means generated archetypes.

## 3. Scope Exclusions (Explicitly Out of Bounds)

- **Mobile Application:** No native iOS or Android app; Mobile browser responsiveness of the Next UI will suffice.
- **Multi-Camera Stitching (Non-Overlapping Fields of View):** Merging identities moving from Camera 1 outside view to Camera 2 inside view is deferred.
- **Hardware Provisioning Scripts:** Defining edge-gateway deployment scripts (balenaOS, etc.) are excluded from MVP software development.
- **Realtime WebSocket Notification:** Alerting managers that "A user is dwelling in electronics right now" via Socket.IO is considered Phase 2. The pipeline will operate on a near-time batch basis.
- **Advanced Predictive ML:** Predicting exactly what a user will buy based on dwell time is too high-risk for MVP. We will stick to unsupervised clustering.

## 4. Engineering Risks
1. **False Identity Merging (False Positives):** Re-ID assigning a single session token to two users who look alike. *Mitigation: Tuning cosine similarity threshold tightly during QA.*
2. **GPU Dependency Overheads:** ML models failing to run due to mismatched CUDA libraries. *Mitigation: Strictly versioned `docker-compose.yml` encapsulating the Python execution environment.*
3. **Database Bloat:** Writing a row for every single frame is unsustainable. *Mitigation: The vision engine will only hit the database (or API) upon state-change events (e.g., Entering/Exiting zones).*

## 5. Definition of MVP "Done"
- The user can boot the Next.js frontend, configure a mock camera and zone coordinates.
- Start the Python pipeline feeding it an MP4 test video.
- Observe the video processing in real-time or faster.
- Visit the Dashboard and correctly see the aggregated footfall count matching visual inspection of the video within a 5% margin of error.
