from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..auth import current_user
from ..database import get_db
from ..models import JobDescription, User
from ..schemas import JobIn, JobOut
from ..services.job_parser import parse_job

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


@router.post("", response_model=JobOut, status_code=status.HTTP_201_CREATED)
def create_job(body: JobIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    parsed = parse_job(body.text)
    job = JobDescription(user_id=user.id, title=body.title.strip(), company=(body.company or "").strip() or None,
                         language=parsed["language"], raw_text=body.text, parsed=parsed)
    db.add(job)
    db.commit()
    return job


@router.get("", response_model=list[JobOut])
def list_jobs(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return db.scalars(select(JobDescription).where(JobDescription.user_id == user.id)
                      .order_by(JobDescription.created_at.desc())).all()


@router.delete("/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_job(job_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    job = db.get(JobDescription, job_id)
    if job is None or job.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "job_not_found")
    db.delete(job)
    db.commit()
