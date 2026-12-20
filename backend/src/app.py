import asyncio
from pathlib import Path
from tempfile import gettempdir

from fastapi import APIRouter, FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from text_extraction import get_contents
from processors.process_candidate_docs import create_candidate_graph
from processors.process_job_desc import extract_skills_from_jd
from agents.matcher_agent import match_candiate_skills, print_report
from gemini_retry import (
    GeminiProcessingStatus,
    GeminiRateLimitError,
    GeminiServiceUnavailableError,
)

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
api_router = APIRouter(prefix="/candidate-matcher")


@app.exception_handler(GeminiRateLimitError)
async def handle_gemini_rate_limit(_: Request, exc: GeminiRateLimitError):
    return JSONResponse(status_code=429, content={"detail": str(exc)})


@app.exception_handler(GeminiServiceUnavailableError)
async def handle_gemini_service_unavailable(
    _: Request, exc: GeminiServiceUnavailableError
):
    return JSONResponse(status_code=503, content={"detail": str(exc)})
class MatchRequest(BaseModel):
    candidate_repos: dict[str, dict[str, str]]
    cv_filepath: str
    jd_text: str


@api_router.post("/upload-cv")
async def upload_cv(file: UploadFile = File(...)):
    if file.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Please upload a PDF CV")

    upload_dir = Path(gettempdir()) / "candidate-profiler"
    upload_dir.mkdir(parents=True, exist_ok=True)
    cv_path = upload_dir / f"{Path(file.filename or 'candidate').stem}.pdf"
    cv_path.write_bytes(await file.read())

    return {"cv_filepath": str(cv_path), "filename": file.filename}

@api_router.get("/github-contents")
async def get_github_contents(github_url: str):
    try:
        contents = await get_contents(github_url)
        return {"valid": True, "contents": contents}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@api_router.post("/match")
async def match_candidate(request: MatchRequest):
    processing_status = GeminiProcessingStatus()
    candidate_skill_graph = await create_candidate_graph(
        request.candidate_repos,
        request.cv_filepath,
        processing_status,
    )
    candidate_skill_nodes = [
        data
        for _, data in candidate_skill_graph.nodes(data=True)
        if data.get("type") == "Skill"
    ]
    jd_skills = await extract_skills_from_jd(request.jd_text, processing_status)

    print("Proceeding to match candidate skills against JD skills")

    #match the JD skills against the candidate skills
    match_results = await match_candiate_skills(
        jd_skills,
        candidate_skill_nodes,
        processing_status,
    )
    match_report = print_report(match_results, processing_status)

    return {"result": match_report}

app.include_router(api_router)