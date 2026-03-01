# Testing Strategy

## 1. Core Principles
Testing a system that spans stochastic AI models, deterministic API logic, and reactive frontends requires varied testing layers. Mocks are favored over end-to-end integration tests where testing against live PyTorch models is prohibitively slow.

## 2. Vision Engine Testing (Python)
Since AI model accuracy (YoLo bounding boxes) is inherently probabilistic, we test the *wrapper logic*, not the AI's "vision" capability (which is proven by standard COCO datasets).
- **Mock Inference Tests:** Feed the tracker/Re-ID components hardcoded NumPy arrays mimicking bounding box outputs and assert the `track_id` assignments behave as expected over frame steps.
- **Math/Geometric Unit Tests:** `pytest` suites verifying that given specific $(x, y)$ centroids and polygon coordinate arrays, the Ray Casting `Point-in-Polygon` returns the correct boolean (`IN_ZONE` vs `OUT_ZONE`).
- **Token Persistence Tests:** Generate two mocked embeddings $V_a, V_b$ directly and test the Cosine Similarity math against expected thresholds, verifying it triggers the `MERGE_ID` or `NEW_ID` logic correctly.

## 3. API & Data Layer Testing (Node)
Testing the stateless translation of events to database rows.
- **Unit Tests (`Jest`/`Vitest`):** Assess the data transformation functions (e.g., ensuring calculating dwell times between two arbitrary ISO timestamps correctly handles timezone edges and partial seconds).
- **Integration Tests:** Spin up a local Supabase Docker container or a dedicated test-branch database.
  - Send POST mock `zone_event` bodies to the backend API.
  - Assert the row is inserted correctly in Postgres.
  - Query `GET /analytics/summary` and assert the computed math aggregates the mock data accurately.

## 4. Frontend Testing (React/Next)
Focus on usability and correctness of the visualized data.
- **Component Tests (React Testing Library):** Assert the KPI cards render correctly given a mock JSON blob from the API. Check that if the Dwell Time is null, the UI gracefully displays "N/A" rather than breaking.
- **E2E Tests (Cypress or Playwright):** (Deferred to post-MVP) Standard flow logging into the Dashboard, changing the date filter, and verifying the URL parameter updates and fires a new backend query.

## 5. System wide 'Ground Truth' QA
The final definitive test of the application before release involves manual Ground-Truth comparison:
1. Provide the Python Vision Engine a pre-recorded 5-minute MP4 video of a store with specifically demarcated zones.
2. Manually watch the video and log:
   - "Person A entered Zone 1 at 00:30, Left at 01:10 (Dwell: 40s)"
   - "Person B entered Zone 2 at 02:15, Left at 02:40 (Dwell: 25s)"
3. Run the processing pipeline E2E on that video.
4. Load the Next.js Dashboard.
5. **Acceptance:** Does the `GET /analytics/zones` endpoint and Dashboard display the exact dwell time within an acceptable $\pm 10\%$ error margin of the manual ground truth?

## 6. Security Testing
- Ensure Supabase Row Level Security (RLS) policies accurately block `Tenant A` from querying `Tenant B`'s session trace IDs.
- Ensure all API endpoints handling camera outputs check for valid secret headers before ingestion.
