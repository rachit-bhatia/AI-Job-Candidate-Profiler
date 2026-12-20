# AI-Job-Candidate-Profiler
Matches a candidate's skills to a job description by comparing the candidate's GitHub projects and CV against the job requirements

The app has three steps:

1. Enter a GitHub profile URL to fetch the candidate's repository contents.
2. Upload the candidate's CV as a PDF.
3. Paste a job description and run the match.

## Project structure

- `backend/`: FastAPI service that fetches GitHub contents, parses the CV and runs the Gemini-based matching.
- `profiler-react-app/`: React + Vite frontend.

## Prerequisites

- Python 3
- Node.js 20.19+ or 22.12+ (required by Vite)
- A [Gemini API key](https://aistudio.google.com/apikey)

## Backend

From the project root:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
```

Create `backend/.env` with your API key:

```
GEMINI_API_KEY=your_api_key_here
```

Start the server from `backend/src` (the modules import each other by name, so the working directory matters):

```bash
cd backend/src
uvicorn app:app --reload --port 8000
```

The API is served at `http://127.0.0.1:8000/candidate-matcher`. The first run downloads the `all-MiniLM-L6-v2` embedding model, so it needs an internet connection and takes longer to start.

## Frontend

In a second terminal:

```bash
cd profiler-react-app
npm install
npm run dev
```

Open `http://localhost:5173`. In development, Vite proxies `/candidate-matcher` requests to the backend on port 8000, so start the backend first.

## API endpoints

All routes are prefixed with `/candidate-matcher`.

| Method | Route | Purpose |
|---|---|---|
| GET | `/github-contents?github_url=` | Fetch README and text files from a GitHub profile's repositories |
| POST | `/upload-cv` | Upload a PDF CV and get back its stored file path |
| POST | `/match` | Match the candidate against a job description |