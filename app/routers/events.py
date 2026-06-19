from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import EventCreate, EventResponse
from app.services import event_service

router = APIRouter(prefix="/events", tags=["Events"])


@router.post("/", response_model=EventResponse, status_code=201)
def create_event(payload: EventCreate, db: Session = Depends(get_db)):
    try:
        event = event_service.create_event(db, payload)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return _to_response(event)


@router.get("/", response_model=List[EventResponse])
def list_events(
    upcoming_only: bool = Query(False, description="Return only future events"),
    sort_by_date: bool = Query(True,  description="Sort events by date ascending"),
    db: Session = Depends(get_db),
):
    events = event_service.list_events(db, upcoming_only=upcoming_only, sort_by_date=sort_by_date)
    return [_to_response(e) for e in events]


@router.get("/{event_id}", response_model=EventResponse)
def get_event(event_id: str, db: Session = Depends(get_db)):
    event = event_service.get_event(db, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    return _to_response(event)


# ── helpers ──────────────────────────────────────────────────────────

def _to_response(event) -> EventResponse:
    return EventResponse(
        id=event.id,
        name=event.name,
        total_seats=event.total_seats,
        available_seats=event.available_seats,
        total_registrations=len(event.active_registrations),
        event_date=event.event_date,
        created_at=event.created_at,
    )
