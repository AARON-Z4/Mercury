# User Stories and Acceptance Criteria

## 1. Epic: Video Ingestion and Processing

### **US 1.1: Video Upload & Stream Initialization**
**As a** System Admin,
**I want to** initialize the vision pipeline using either a local webcam feed or a recorded video file,
**So that** the system has the raw input necessary to generate insights.

**Acceptance Criteria:**
- System successfully accepts an MP4/video file or connects to a webcam stream.
- The pipeline normalizes the feed to a consistent FPS.
- If the stream is corrupted or unsupported, the system logs an error and alerts the user gracefully.

---

## 2. Epic: Core Computer Vision Analytics

### **US 2.1: Person Detection and Tracking**
**As a** system process,
**I want to** detect individuals and track their movement frame-by-frame,
**So that** the system can generate raw spatial coordinates for analytics.

**Acceptance Criteria:**
- YOLOv8 successfully identifies human bounds and assigns confidence scores.
- ByteTrack maintains Track IDs for continuous frames without generating excessive new IDs.
- The system gracefully handles missing frames or short 1-2 second occlusions without losing track completely.

### **US 2.2: Re-Identification and Token Mapping**
**As a** system process,
**I want to** extract anonymous appearance embeddings and map them to persistent session tokens,
**So that** if a person returns to the frame or recovers from tracking loss, their session data remains historically unified.

**Acceptance Criteria:**
- OSNet generates a valid feature embedding for each tracked entity.
- The token mapping engine successfully merges broken tracks if the appearance similarity score passes a defined threshold.
- No biometric face data is stored in the database.

---

## 3. Epic: Behavioral Analytics and Zones

### **US 3.1: Zone Interaction Logging**
**As a** Store Manager,
**I want the** system to map customer movement to predefined physical zones (e.g., Electronics, Apparel),
**So that** I know exactly which areas are experiencing foot traffic.

**Acceptance Criteria:**
- A visitor's persistent bounding box centroid crossing into a defined polygon/coordinate space logs a `ZoneEvent`.
- The system correctly handles a visitor straddling or quickly bouncing between two zones.

### **US 3.2: Dwell-Time Computation**
**As a** Store Manager,
**I want to** see the aggregated and specific dwell-times for visitors inside different zones,
**So that** I can determine which displays capture the most attention.

**Acceptance Criteria:**
- Dwell time is calculated accurately as the delta between `zone_enter` and `zone_exit` timestamps.
- Partial sessions (visitor still in the zone when processing stops) have a defensive calculation fallback.
- Dwell times are aggregated over selected time windows (hourly, daily).

---

## 4. Epic: Data Visualization and Dashboard

### **US 4.1: High-Level Analytics Dashboard**
**As a** Store Manager,
**I want to** view a daily summary of footfall, average dwell times, and busiest zones,
**So that** I can make quick staffing and layout decisions.

**Acceptance Criteria:**
- Dashboard fetches data from `GET /analytics/summary` and renders promptly.
- Includes a bar chart or heat map showing the most populated zones.
- Displays the total unique store visit sessions for the day.

### **US 4.2: Session Journey Exploration**
**As a** Business Analyst,
**I want to** click into an individual anonymized session and see the path they took through the store,
**So that** I can understand the micro-behavior of individual shoppers.

**Acceptance Criteria:**
- List of recent sessions is accessible via `GET /sessions`.
- Clicking a session reveals their chronological zone interactions and respective dwell times.

### **US 4.3: ML Behavioral Insights**
**As a** Business Analyst,
**I want to** see grouped clusters of visitor behaviors (e.g., "Quick Buyers" vs. "Window Shoppers"),
**So that** I can tailor store experiences to the prominent customer archetypes.

**Acceptance Criteria:**
- ML Engine runs K-Means on aggregated dwell/zone features.
- Dashboard displays at least 2 to 3 distinct visual clusters mapped via `GET /ml/clusters`.
- Clusters are labeled dynamically or have easily readable descriptions based on their primary features.
