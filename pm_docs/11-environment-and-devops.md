# Environment and DevOps Strategy

## 1. Overview
The infrastructure strategy is designed to decouple the high-latency GPU-bound computer vision processes from the low-latency web application dashboard. This ensures that a bogged-down vision model does not slow down the user interface.

## 2. Environment Specifications

### High-Tier Vision Execution (Python Engine)
The deep learning pipeline requires optimized hardware.
- **Local Dev:** M-Series Mac / Local Windows PC with minimum 16GB RAM. Python 3.10+ via Conda or Pyenv.
- **Production (Cloud Alternative):** AWS EC2 `g4dn.xlarge` instances equipped with NVIDIA T4 GPUs for affordable inference.
- **Edge Deployment (Future):** NVIDIA Jetson Orin Nano modules physically installed inside stores, streaming results back securely. 

### Web and API Environments (Node/Next)
The web tier is stateless and extremely lightweight.
- **Local Dev:** Node v18+, `pnpm` workspaces.
- **Production Frontend:** Vercel (Edge network deployment).
- **Production Backend API:** Railway.app or Render.com for containerized Node instances.
- **Database:** Supabase Cloud Postgres (managed, providing built-in auth and postgREST).

## 3. DevOps Pipeline (CI/CD)

### Version Control Strategy
- Monorepo via GitHub (`/apps/frontend`, `/apps/vision-engine`, `/packages/core`).
- Branching model: Trunk-based development with feature branches (`feat/re-id-tuning`, `fix/dashboard-chart`).

### Continuous Integration (CI)
- **Frontend/Backend:** GitHub Actions run `pnpm install`, `pnpm run lint`, and standard unit tests on every PR.
- **Vision:** Python specific linters (`flake8`, `black`) and unit tests for coordinate mapping logic (mocking the heavy PyTorch inference).

### Continuous Deployment (CD)
- **Frontend:** Vercel Git integration. Commits to `main` trigger automatic builds and cache purges. Preview environments are automatically spun up for PRs.
- **Database:** Prisma/Supabase CLI handles automated schema migrations via GitHub actions before the Node app deploys.
- **Vision Backend:** Dockerized Image built via GitHub Actions and pushed to AWS ECR / Railway depending on target architecture. E.g., `FROM pytorch/pytorch:2.0.0-cuda11.7-cudnn8-runtime`.

## 4. Observability and Monitoring

### Vision Performance Metrics
- **FPS (Frames Per Second) Logging:** Essential. If processing drops below real-time threshold (10 FPS for ByteTrack stability), alerts should fire.

### Backend/Dashboard Tracing
- Vercel Analytics for dashboard load times and API routing latency.
- Supabase Dashboard for monitoring slow queries returning zone aggregations over large date ranges.

### Event Streaming 
- The Vision Engine will emit heartbeat packets alongside Zone Events to confirm the camera feed string is alive. If `GET /api/health/cameras` fails, UI flags the location as "Camera Offline."
