# Product Requirements Document (PRD)

## 1. Product Overview
**Product Name:** Vision-Driven Retail Behavior Analytics SaaS
**Vision:** Empower retail store managers and business analysts with actionable behavioral analytics derived directly from camera and video streams, without requiring expensive, specialized IoT hardware arrays.
**Core Philosophy:** "Don't just build it right; build the right thing." We aim to deliver precise, privacy-preserving, and highly actionable insights into customer presence, movement patterns, and engagement.

## 2. Problem Statement
Traditional retail analytics systems rely heavily on complex hardware installations (like LiDAR, beacons, or specialized sensors) or rudimentary door counters. These solutions fail to provide deep behavioral insights such as zone interaction or dwell times. Retailers lack a software-centric, scalable solution that leverages existing or simple camera feeds to understand how customers truly engage with their physical spaces.

## 3. Target Users & Buyer Personas
1. **Retail Store Managers (End Users):** Need to understand peak hours, crowded zones, and overall visitor flow to optimize staffing and store layout.
2. **Business Analysts & Merchandisers (End Users):** Require deep insights into dwell time per product zone to measure campaign effectiveness and optimize product placement.
3. **Academic/Research Evaluators (Secondary):** Need verifiable data points on tracking consistency and behavior clustering.

## 4. Value Proposition
A seamless, modular SaaS platform that transforms raw video feeds into structured, actionable behavioral insights using advanced Computer Vision (YOLOv8, ByteTrack, OSNet) and Machine Learning (Clustering).

## 5. Key Features (MVP Scope)
1. **Video/Camera Ingestion:** Support for processing both live webcam feeds and recorded video files.
2. **Visitor Detection & Tracking:** Accurate multi-object tracking (ByteTrack) with person detection (YOLOv8) to monitor movements.
3. **Identity Continuity (Re-ID):** Privacy-preserving person Re-Identification (OSNet) using appearance embeddings to maintain session integrity even across brief occlusions.
4. **Zone Analytics:** Map customer paths to specific physical zones within the store.
5. **Dwell-Time Computation:** Accurately calculate how long customers spend in defined zones.
6. **Behavioral Discovery (ML):** K-Means clustering to uncover common shopper archetypes and behavior patterns.
7. **SaaS Dashboard:** A responsive, Next.js-based frontend for visualizing KPIs, exploring session paths, and reviewing ML insights.

## 6. Out of Scope for MVP
- Multi-camera network deployments (stitching identities across disjointed camera views).
- Point-of-Sale (POS) data integration.
- Hardware-side edge optimizations (focusing purely on the cloud architecture first).
- Real-time instant alerts (e.g., "Customer needs help in Zone A").

## 7. Non-Functional Requirements
- **Privacy First:** Absolutely NO Personally Identifiable Information (PII) or biometric facial data is stored. We only use anonymized appearance embeddings and session tokens.
- **Scalability:** Stateless backend architecture with database indexing, allowing the platform to scale easily across multiple tenants and store locations.
- **Performance:** System must handle FPS normalization smoothly and reliably attribute dwell time without data loss during traffic spikes.
- **Security:** Secure API endpoints, authenticated dashboard access, and robust separation of tenant data via Supabase row-level security.

## 8. Success Metrics (KPIs)
- **Technical Metrics:** 
  - High bounding-box detection accuracy (YoLo mAP).
  - High Re-ID similarity continuity (minimizing ID switches).
- **Product Metrics:** 
  - Accuracy of dwell-time compared to manual ground-truth reviews.
  - Dashboard load time under < 2s.

## 9. Future Horizons (Post-MVP)
- Multi-camera Re-Identification.
- Predictive conversion models based on dwell time and path flow.
- Seamless stream-processing pipelines for real-time live monitoring.
