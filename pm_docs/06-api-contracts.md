# API Contracts

## 1. Overview
The system relies on a RESTful API to communicate between the Vision Processing Layer and the Backend Analytics Layer, as well as between the Frontend Dashboard and the Data Layer. Most dashboard requests will go directly through Supabase clients, but dedicated business logic REST endpoints exist for ingestion and complex queries.

**Base URL:** `/api/v1`

---

## 2. Ingestion APIs (Vision -> Backend)

### 2.1 Process Video Output
Used by the Python Computer Vision script to send batch spatial and session data to the Node/Python Analytics API after processing.

- **Endpoint:** `POST /vision/run`
- **Description:** Submit a payload containing processed zone events and track mappings from the vision pipeline.
- **Request Body:**
  ```json
  {
    "camera_id": "uuid",
    "timestamp": "2024-03-01T10:00:00Z",
    "active_sessions": [
      {
        "session_token": "abc-123",
        "current_zone_id": "uuid-zone-1",
        "last_seen": "10:00:00Z",
        "event_type": "ENTER"
      }
    ]
  }
  ```
- **Response (200 OK):**
  ```json
  { "status": "success", "processed_events": 1 }
  ```

---

## 3. Analytics APIs (Frontend -> Backend)

### 3.1 Get Dashboard Summary
- **Endpoint:** `GET /analytics/summary`
- **Query Params:** `?store_id=uuid&date=YYYY-MM-DD`
- **Description:** Returns high-level KPIs for the specified date.
- **Response (200 OK):**
  ```json
  {
    "total_visitors": 145,
    "average_dwell_time_sec": 340,
    "top_zone": {
      "zone_name": "Apparel",
      "total_dwell_sec": 45000
    }
  }
  ```

### 3.2 Get Zone Analytics
- **Endpoint:** `GET /analytics/zones`
- **Query Params:** `?store_id=uuid&date=YYYY-MM-DD`
- **Description:** Returns dwell time breakdown for all zones.
- **Response (200 OK):**
  ```json
  {
    "zones": [
      {
        "zone_id": "uuid",
        "zone_name": "Electronics",
        "visitor_count": 89,
        "avg_dwell_sec": 120
      }
    ]
  }
  ```

### 3.3 List Sessions
- **Endpoint:** `GET /sessions`
- **Query Params:** `?store_id=uuid&limit=50&offset=0`
- **Description:** Returns a paginated list of individual shopping sessions.
- **Response (200 OK):**
  ```json
  {
    "data": [
      {
        "session_id": "uuid",
        "session_token": "abc-123",
        "start_time": "2024-03-01T10:05:00Z",
        "total_duration_sec": 150
      }
    ],
    "pagination": { "next_offset": 50 }
  }
  ```

### 3.4 Get Session Details
- **Endpoint:** `GET /sessions/{id}`
- **Description:** Returns chronological flow of a single user.
- **Response (200 OK):**
  ```json
  {
    "session_id": "uuid",
    "journey": [
      {
        "zone_name": "Entrance",
        "enter_time": "10:05:00Z",
        "exit_time": "10:05:10Z",
        "dwell_sec": 10
      },
      {
        "zone_name": "Apparel",
        "enter_time": "10:05:15Z",
        "exit_time": "10:07:05Z",
        "dwell_sec": 110
      }
    ]
  }
  ```

### 3.5 Get ML Clusters
- **Endpoint:** `GET /ml/clusters`
- **Query Params:** `?store_id=uuid`
- **Description:** Retrieves the latest computed behavioral archetypes.
- **Response (200 OK):**
  ```json
  {
    "clusters": [
      {
        "cluster_name": "Browser",
        "percentage_of_users": 65.5,
        "key_features": "Low Dwell, High Zone Count"
      }
    ]
  }
  ```
