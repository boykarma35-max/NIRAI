# NIRAI

React frontend scaffold for generation workflows:

- Image → Video generation form
- Text → Video generation form
- Image generation form
- Job status tracker
- Video download interface

## Getting started

```bash
npm install
npm run dev
```

## API integration

By default, the app runs in a local mock mode that simulates job progress and returns placeholder media URLs.

To point the frontend at a real backend:

- Set `VITE_API_BASE_URL` (e.g. `http://localhost:8080`)
- Optionally set `VITE_USE_MOCK_API=false`

Expected (suggested) endpoints:

- `POST /jobs` → returns a job object
- `GET /jobs` → returns an array of jobs
- `GET /jobs/:jobId` → returns a job object
