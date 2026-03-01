# Vision Logic Engine Spec

## 1. Objective
Define the core computational pipelines executed by the Vision Engine module. This focuses on taking raw bounding-box tracking points and converting them into persistent shopper sessions, zone boundaries, and dwell-time events without storing visual PII.

## 2. Core Logic Flows

### 2.1 Object Detection (YOLOv8)
**Input:** Raw image matrix (frame) at $H \times W \times 3$.
**Logic:**
1. Pass frame through inference engine.
2. Filter outputs specifically for Class `0` (Person).
3. Apply Non-Maximum Suppression (NMS) confidence threshold (e.g., `> 0.50`).
**Output:** Array of detection boxes: `[[x1, y1, x2, y2, conf_score], ...]`

### 2.2 Short-Term Tracking (ByteTrack)
**Input:** Output of Object Detection (Bounding Boxes).
**Logic:**
1. Execute Kalman Filter-based association across temporal frames.
2. If bounding box aligns with a past prediction, update track.
3. If track disappears for brief duration (e.g., < 30 frames), keep ID alive as "lost".
**Output:** Filtered Array: `[[track_id, x1, y1, x2, y2, conf_score], ...]`

### 2.3 Feature Extraction (OSNet)
**Input:** Image crop of the person from the current frame defined by `[x1, y1, x2, y2]`.
**Logic:**
1. Normalize bounding box crop to `256 x 128` pixels.
2. Pass through OSNet layer.
3. Extract `512` dimensional floating-point embedding vector.
**Output:** Feature Vector `V_{emb}` for each `track_id` in the frame.

### 2.4 Token Mapping & Persistence
**Input:** Current `track_id` and corresponding `V_{emb}`.
**Logic:**
1. Compare current `V_{emb}` against the 'Historical Embedding Pool'. 
2. Calculate purely mathematically via Cosine Similarity: $Sim(V_a, V_b) = \frac{A \cdot B}{||A|| \ ||B||}$.
3. If $Sim > \text{Similarity Threshold}$ (e.g., `0.85`):
   - Map `track_id` to existing `session_token`.
4. Else:
   - Create new `session_token`.
**Output:** Dict matching `track_id -> session_token`.

### 2.5 Spatial Computation (Zone Engine)
**Input:** `session_token` and coordinates `[x1, y1, x2, y2]`.
**Logic:**
1. Compute "foot location" centroid: $C_x = \frac{x1 + x2}{2}$, $C_y = y2$. (Using bottom edge represents where feet touch the ground).
2. For each defined Zone polygon $P$:
   - Execute Point-in-Polygon Ray Casting algorithm.
   - If foot centroid $(C_x, C_y)$ is inside $P$:
     - State = `IN_ZONE`
3. If previous state was outside zone and current is `IN_ZONE`: Emit `ENTER` Event.
4. If previous state was inside zone and current is outside: Emit `EXIT` Event.
**Output:** Sequence of `ZoneEvent` (`session_token`, `zone_id`, `ENTER|EXIT`, `timestamp`).

### 2.6 Basic Data Offloading Requirements
- **Aggregation:** Do not hammer the Node/Next backend. Buffer ZoneEvents over small intervals (e.g., 5 seconds) and execute HTTP POST batch.
- **Fail Safe:** If the vision engine crashes, it should pick up the video file close to where it failed, generating new `session_tokens` but relying on the Re-ID backend or ML engine to eventually merge split sessions.
