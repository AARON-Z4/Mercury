# Vision-Driven Retail Analytics SaaS - Project Plan

## 1. Overview
This project aims to build a Vision-Driven Retail Behavior Analytics SaaS MVP. It will process camera feeds to track user movements and aggregate dwell times across defined physical zones, delivering actionable insights via a web dashboard.

## 2. Project Type
**WEB / BACKEND** (Next.js Dashboard + Python AI processing + Supabase backend)

## 3. Success Criteria
- Accurately process video feeds to track visitor moving paths using YOLOv8, ByteTrack, and OSNet.
- Successfully compile entry/exit and dwell times for defined target zones into Supabase.
- Web dashboard successfully aggregates real-time data from Supabase DB to display KPI metrics to end users with a < 2s load time. 

## 4. Tech Stack
- **AI/Vision Engine:** Python, PyTorch, YOLOv8, ByteTrack, OSNet (Re-ID), NumPy, OpenCV. (Chosen for privacy-preserving, local processing)
- **Database / Backend:** Supabase (PostgreSQL, Row-Level Security, Auth).
- **Web App:** Next.js (App Router), React, Tailwind CSS, Recharts. (Chosen for fast MVP delivery and rich data visualization)
- **Machine Learning (Post-processing):** Scikit-learn (K-Means Clustering).

## 5. File Structure (Target)
```
/
├── .agent/              # AI Agent configuration
├── pm_docs/             # Project Management specs
├── vision_engine/       # Python CV Processing
│   ├── models/          # Pre-trained models
│   ├── core/            # YoLo, FastReID wrappers
│   ├── tracker/         # ByteTrack & State management
│   └── main.py          # Entry point
├── web_app/             # Next.js Dashboard
│   ├── app/             # Application routes
│   ├── components/      # UI components (Tailwind)
│   ├── lib/             # Supabase clients
│   └── public/          # Assets
└── db/                  # Supabase schema definitions
```

## 6. Task Breakdown

### Phase 1: AI Engine Core
- **Task 1.1:** Setup Python environment and dependencies (PyTorch, YOLO, ByteTrack).
  - Agent: `backend-specialist` | Skill: `python-patterns`
  - Input: Empty folder -> Output: `requirements.txt` and base `main.py` -> Verify: Run empty script successfully.
- **Task 1.2:** Implement video ingestion and bounding-box tracking.
  - Agent: `backend-specialist` | Skill: `python-patterns`
  - Input: MP4 file -> Output: Bounding boxes with tracking IDs -> Verify: Outputs `.mp4` with boxes.
- **Task 1.3:** Implement Re-ID logic using OSNet and feature clustering.
  - Agent: `backend-specialist` | Skill: `python-patterns`
  - Input: Bounding boxes -> Output: Re-Identified tracking across occlusions -> Verify: ID continuity over test video.
- **Task 1.4:** Point-in-Polygon mapping for specific store zones.
  - Agent: `backend-specialist` | Skill: `python-patterns`
  - Input: Coordinates -> Output: Zone assignments -> Verify: Math checks out for test coordinates.

### Phase 2: Database & DB Integration
- **Task 2.1:** Setup Supabase and PostgreSQL schemas for `sessions`, `zones`, `events`.
  - Agent: `database-architect` | Skill: `database-design`
  - Input: Schema definition -> Output: Active tables in Supabase -> Verify: Manual insert successful.
- **Task 2.2:** Connect Python engine to Supabase via API.
  - Agent: `backend-specialist` | Skill: `python-patterns`
  - Input: DB credentials -> Output: DB ingestion script -> Verify: Tracks and inserts real events into DB.
- **Task 2.3:** Add Supabase RLS policies for tenant data isolation.
  - Agent: `security-auditor` | Skill: `database-design`
  - Input: SQL policies -> Output: Secure tenant constraints -> Verify: Test user cannot read other tenant rows.

### Phase 3: Web Dashboard (Frontend MVP)
- **Task 3.1:** Init Next.js Web Application and layout routing.
  - Agent: `frontend-specialist` | Skill: `nextjs-react-expert`
  - Input: `npx create-next-app` -> Output: Base folder structure -> Verify: `npm run dev` works.
- **Task 3.2:** Implement UI components (Cards, Tables, Charts).
  - Agent: `frontend-specialist` | Skill: `frontend-design`
  - Input: Mock data -> Output: Functional React components -> Verify: Visual check on components.
- **Task 3.3:** Integrate Supabase Data Fetching logic.
  - Agent: `frontend-specialist` | Skill: `nextjs-react-expert`
  - Input: Next.js pages -> Output: Real data pulled into UI -> Verify: Dashboard matches Postgres data exactly.

### Phase 4: Machine Learning Insights 
- **Task 4.1:** Implement Python script for K-Means clustering on behaviour logs.
  - Agent: `backend-specialist` | Skill: `python-patterns`
  - Input: Extracted session logs -> Output: Cluster associations -> Verify: Distinct clusters identified.
- **Task 4.2:** Build Insights tab on Next.js frontend to show behaviour clusters.
  - Agent: `frontend-specialist` | Skill: `nextjs-react-expert`
  - Input: Cluster data -> Output: Visualization -> Verify: Unsupervised insights render properly.

## 7. Phase X: Verification
- [ ] Run Lint / Type Checks
- [ ] Code Quality Audit
- [ ] Accessibility Evaluation
- [ ] Complete E2E tests for Frontend and Python Inference

## ✅ PHASE X COMPLETE
*Pending*
