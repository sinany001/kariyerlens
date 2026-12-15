from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..auth import current_user
from ..database import get_db
from ..models import CV, Analysis, JobDescription, User
from ..schemas import AnalysisIn, AnalysisOut, AnalysisSummary
from ..services.cv_parser import parse_cv
from ..services.job_parser import parse_job
from ..services.matcher import match
from ..services.recommender import recommend
from ..services.skills import skill_dict

router = APIRouter(prefix="/api/analyses", tags=["analyses"])


def _summary_fields(a: Analysis) -> dict:
    return {"job_title": a.job.title, "company": a.job.company, "cv_filename": a.cv.filename}


def run_analysis(cv: CV, job: JobDescription, lang: str, use_llm: bool) -> tuple[dict, str]:
    # Re-parse from the stored text so CVs and postings saved before a parser improvement benefit from it.
    cv.parsed = parse_cv(cv.raw_text)
    job.parsed = parse_job(job.raw_text)
    result = match(cv.parsed, cv.raw_text, job.parsed, job.raw_text, lang)
    advice, source = recommend(cv.raw_text, job.raw_text, cv.parsed, job.parsed, result, lang, use_llm)
    result |= advice
    result["cv_profile"] = {
        "language": cv.parsed["language"],
        "sections": cv.parsed["sections_found"],
        "experience_months": cv.parsed["experience_months"],
        "education": cv.parsed["education"],
        "skills": [skill_dict(sid, lang) | {"evidence": info["evidence"]} for sid, info in cv.parsed["skills"].items()],
    }
    result["job_profile"] = {
        "language": job.parsed["language"],
        "min_years": job.parsed["min_years"],
        "is_entry_level": job.parsed["is_entry_level"],
    }
    return result, source


@router.post("", response_model=AnalysisOut, status_code=status.HTTP_201_CREATED)
async def create_analysis(body: AnalysisIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    cv, job = db.get(CV, body.cv_id), db.get(JobDescription, body.job_id)
    if cv is None or cv.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "cv_not_found")
    if job is None or job.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "job_not_found")
    lang = body.output_language or user.preferred_language
    # The LLM call can take a while; keep it off the event loop.
    result, source = await run_in_threadpool(run_analysis, cv, job, lang, body.use_llm)
    analysis = Analysis(user_id=user.id, cv_id=cv.id, job_id=job.id, output_language=lang,
                        score=result["score"], result=result, recommendation_source=source)
    db.add(analysis)
    db.commit()
    db.refresh(analysis)
    return AnalysisOut(**_base(analysis), result=analysis.result)


def _base(a: Analysis) -> dict:
    return {
        "id": a.id, "cv_id": a.cv_id, "job_id": a.job_id, "score": a.score, "output_language": a.output_language,
        "recommendation_source": a.recommendation_source, "created_at": a.created_at, **_summary_fields(a),
    }


@router.get("", response_model=list[AnalysisSummary])
def list_analyses(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Analysis).where(Analysis.user_id == user.id).order_by(Analysis.created_at.desc())).all()
    return [AnalysisSummary(**_base(a)) for a in rows]


@router.get("/{analysis_id}", response_model=AnalysisOut)
def get_analysis(analysis_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    a = db.get(Analysis, analysis_id)
    if a is None or a.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "analysis_not_found")
    return AnalysisOut(**_base(a), result=a.result)


@router.delete("/{analysis_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_analysis(analysis_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    a = db.get(Analysis, analysis_id)
    if a is None or a.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "analysis_not_found")
    db.delete(a)
    db.commit()
