# Systems Optimization Copilot

AI-powered debugging copilot for CUDA, C++, linker, and build errors. It searches live docs, extracts relevant context, and synthesizes a fix with sources.

## Features
- Multi-step pipeline: Search → Filter → Scrape → Reason → Format
- Streaming progress updates (SSE)
- Dark terminal-style UI
- Structured output: analysis, fix steps, and sources

## Tech Stack
- Backend: FastAPI (Python)
- Frontend: Next.js + Tailwind CSS
- APIs: You.com Search, Contents, and Agents

## Project Structure
```
backend/   # FastAPI app and pipeline
frontend/  # Next.js UI
```

## Prerequisites
- Python 3.10+
- Node.js 18+
- You.com API key(s)

## Environment Variables
Create `backend/.env` (do not commit secrets):
```
YDC_API_KEY=your_ydc_key
YOU_API_KEY=your_agents_key
```

## Install
Backend:
```
python -m pip install -r backend/requirements.txt
```

Frontend:
```
cd frontend
npm install
```

## Run Locally
Backend (port 8002):
```
cd backend
python -m uvicorn app.main:app --port 8002
```

Frontend:
```
cd frontend
npm run dev
```

Open: `http://localhost:3000`

## API Endpoints
- `POST /debug` → returns `{ analysis, solution, sources }`
- `POST /debug/stream` → SSE progress + final result
- `GET /health`

## Testing
Paste any error log into the UI. Example:
```
nvcc fatal   : Value 'sm_90a' is not defined for option 'gpu-architecture'
/usr/local/cuda-11.8/bin/nvcc -gencode arch=compute_90a,code=sm_90a -o main main.cu
make: *** [Makefile:12: main] Error 1
```

Optional context:
```
Ubuntu 22.04, CUDA 11.8, GCC 12, building with cmake
```

## Troubleshooting
- **Failed to fetch**: confirm backend is running and `NEXT_PUBLIC_API_URL` points to it.
- **403 from Search API**: key not authorized for Search/Contents.
- **Agents 422**: verify Agents API access and request format.

## Deploy (Free)
Recommended free stack: **Render (backend)** + **Vercel (frontend)**.

### Backend on Render
1) Go to Render and connect this GitHub repo.
2) Choose **New Web Service** → select the repo.
3) Render will detect `render.yaml`.
4) Add environment variables:
   - `YDC_API_KEY`
   - `YOU_API_KEY`
5) Deploy and copy the backend URL (e.g. `https://your-service.onrender.com`).

### Frontend on Vercel
1) Go to Vercel and import the repo.
2) Framework: **Next.js**
3) Set Environment Variable:
   - `NEXT_PUBLIC_API_URL` = your Render backend URL
4) Deploy.

## License
MIT
