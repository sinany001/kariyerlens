from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..auth import current_user
from ..config import settings
from ..database import get_db
from ..models import CV, User
from ..schemas import CVDetail, CVOut
from ..services.cv_parser import parse_cv
from ..services.document import UnsupportedDocument, extract_text

router = APIRouter(prefix="/api/cvs", tags=["cvs"])


@router.post("", response_model=CVDetail, status_code=status.HTTP_201_CREATED)
async def upload_cv(file: UploadFile = File(...), user: User = Depends(current_user), db: Session = Depends(get_db)):
    data = await file.read()
    if len(data) > settings.upload_max_mb * 1024 * 1024:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "file_too_large")
    try:
        text = extract_text(file.filename or "cv", data)
    except UnsupportedDocument as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(e))
    except Exception:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Could not read the document.")
    parsed = parse_cv(text)
    cv = CV(user_id=user.id, filename=file.filename or "cv", language=parsed["language"], raw_text=text, parsed=parsed)
    db.add(cv)
    db.commit()
    return cv


@router.get("", response_model=list[CVOut])
def list_cvs(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return db.scalars(select(CV).where(CV.user_id == user.id).order_by(CV.created_at.desc())).all()


def _get_owned(db: Session, cv_id: int, user: User) -> CV:
    cv = db.get(CV, cv_id)
    if cv is None or cv.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "cv_not_found")
    return cv


@router.get("/{cv_id}", response_model=CVDetail)
def get_cv(cv_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return _get_owned(db, cv_id, user)


@router.delete("/{cv_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_cv(cv_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.delete(_get_owned(db, cv_id, user))
    db.commit()
