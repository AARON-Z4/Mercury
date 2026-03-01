# Database Schema Design

## 1. Overview
The database uses PostgreSQL (via Supabase). The schema is designed for highly analytical workloads (OLAP-lite), meaning denormalization in specific areas (like caching aggregate dwell times) is prioritized to ensure the Next.js dashboard remains fast.

## 2. Core Tables

### `stores`
Represents a physical retail location.
- **id** (UUID, PK)
- **name** (String)
- **created_at** (Timestamp)

### `cameras`
Represents a camera stream configured for a specific store.
- **id** (UUID, PK)
- **store_id** (UUID, FK -> stores.id)
- **resolution** (String, e.g., '1920x1080')
- **is_active** (Boolean)
- **created_at** (Timestamp)

### `zones`
Logical polygons defined over the camera feed representing physical areas.
- **id** (UUID, PK)
- **camera_id** (UUID, FK -> cameras.id)
- **name** (String, e.g., 'Apparel Section')
- **polygon_coordinates** (JSONB, array of [x, y] points)
- **created_at** (Timestamp)

---

## 3. Session & Event Tables

### `sessions`
The master record for a unique visitor's visit (tied to their Re-ID appearance token).
- **id** (UUID, PK)
- **store_id** (UUID, FK -> stores.id)
- **session_token** (String/Hash - The anonymous ID mapped from OSNet)
- **start_time** (Timestamp)
- **end_time** (Timestamp, null if ongoing)
- **total_duration_sec** (Integer)
- **ml_cluster_id** (UUID, FK -> ml_clusters.id, nullable)

### `zone_events`
The raw, time-series log of a session moving through zones.
- **id** (UUID, PK)
- **session_id** (UUID, FK -> sessions.id)
- **zone_id** (UUID, FK -> zones.id)
- **event_type** (String: 'ENTER' or 'EXIT')
- **timestamp** (Timestamp)

### `dwell_times`
*Materialized/Aggregated view or specific table representing cleanly calculated dwell per zone per session.*
- **id** (UUID, PK)
- **session_id** (UUID, FK -> sessions.id)
- **zone_id** (UUID, FK -> zones.id)
- **duration_sec** (Integer)
- **date** (Date, used for fast partitioning requests)

---

## 4. Machine Learning Tables

### `ml_clusters`
Defines the output archetypes from the K-Means algorithm.
- **id** (UUID, PK)
- **name** (String, e.g., 'Quick Browser')
- **description** (Text)
- **centroid_features** (JSONB, e.g., `{avg_dwell: 30, zone_count: 1}`)
- **created_at** (Timestamp)

---

## 5. Typical Queries
- **Get Dashboard KPIs:**
  ```sql
  SELECT COUNT(id) as total_visitors, AVG(total_duration_sec) 
  FROM sessions 
  WHERE store_id = '...' AND start_time > 'today';
  ```
- **Get Zone Performance:**
  ```sql
  SELECT z.name, SUM(d.duration_sec) as total_dwell 
  FROM dwell_times d 
  JOIN zones z ON d.zone_id = z.id
  WHERE d.date = 'today'
  GROUP BY z.name;
  ```

## 6. Indexing Strategy
- `sessions.store_id` + `sessions.start_time` (Composite Index for frequent dashboard loading).
- `dwell_times.zone_id` + `dwell_times.date` (Optimizes aggregation queries).
- `zone_events.session_id` (Crucial for rendering individual session flow on the frontend).
