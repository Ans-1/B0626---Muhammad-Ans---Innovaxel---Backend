from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import RegistrationCreate, RegistrationResponse
from app.services import registration_service

router = APIRouter(prefix="/registrations", tags=["Registrations"])


@router.post("/", response_model=RegistrationResponse, status_code=201)
def register_user(payload: RegistrationCreate, db: Session = Depends(get_db)):
    try:
        registration = registration_service.register_user(db, payload)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return registration


@router.delete("/{registration_id}", response_model=RegistrationResponse)
def cancel_registration(
    registration_id: str,
    user_name: str = Query(..., description="Must match the name used at registration"),
    db: Session = Depends(get_db),
):
    try:
        registration = registration_service.cancel_registration(db, registration_id, user_name)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return registration
