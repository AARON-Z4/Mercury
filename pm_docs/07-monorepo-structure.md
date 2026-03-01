# Monorepo Structure

## 1. Philosophy
To maintain velocity and ease of deployment for the MVP, the project will use a Monorepo structure (e.g., managed by Turborepo or simply co-located folders in Git). This allows shared types, concurrent builds, and unified CI/CD pipelines while physically separating the Vision (Python/GPU) subsystem from the Web (Node/TS) subsystem.

## 2. Directory Layout
```text
/neptune-monorepo
│
├── /apps                     # Main runnable applications
│   ├── /frontend             # Next.js Dashboard UI (React/Next.js/TS)
│   ├── /backend-api          # Stateless Node.js API (Express/NestJS/TS or Supabase Edge Functions)
│   └── /vision-engine        # Core Computer Vision pipeline (Python/PyTorch)
│
├── /packages                 # Shared libraries/configs across Node/TS apps
│   ├── /ui                   # Shared UI components (Tailwind, Radix UI)
│   ├── /config               # Shared TypeScript configs, ESLint rules
│   └── /database             # Prisma/Supabase schemas, migrations, shared types
│
├── /data                     # Ignored folder for local test video assets / models
│   ├── /models               # YOLO/OSNet model weights (.pt files)
│   └── /videos               # Sample MP4 input files
│
├── /scripts                  # Automated dev scripts (setup, seeding, run-all)
├── .gitignore
├── pnpm-workspace.yaml       # Monorepo management config
├── package.json
└── README.md
```

## 3. Component Details

### `apps/vision-engine`
- **Environment:** Python 3.10+
- **Deps:** `requirements.txt` (torch, ultralytics, opencv-python, numpy, requests)
- **Role:** Reads video, runs YOLO/ByteTrack/OSNet, maps zones, computes dwell initially, and HTTP POSTs standard JSON payloads to the `/backend-api`.
- **Note:** Because it requires Python and GPU drivers, it is not built with standard Node tools. It has its own Dockerfile specifying CUDA basics.

### `apps/frontend`
- **Environment:** Node.js, Next.js App Router.
- **Role:** User facing SaaS interface. Calls Supabase directly using RLS for reading data, or calls `backend-api` for complex orchestrations.

### `apps/backend-api`
- **Environment:** Node.js / TypeScript.
- **Role:** Exposes endpoints for `vision-engine` to POST data. Writes to Supabase Database. Houses the ML engine clustering logic (can offload to a Python lambda or just use a JS-based ML library for basic KMeans).

## 4. Development Workflow
- **Package Manager:** `pnpm` (fast, efficient workspaces).
- **Start Command:** `pnpm run dev` in the root will concurrently launch the Next.js frontend and the Node backend. 
- **Vision Start:** The vision engine is generally executed independently during dev: `cd apps/vision-engine && python main.py --source /data/videos/sample.mp4`.

## 5. Deployment Boundaries
- **Frontend & Configs:** Deployed automatically to Vercel.
- **Backend API & Database (Supabase Types):** Deployed to Railway / Render, pointing to Supabase Postgres.
- **Vision Engine:** Deployed manually/via CI to a GPU-enabled AWS EC2 (e.g., g4dn) instance or local edge device in the actual store.
