from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy.orm import Session

from app.models import Event
from app.schemas import EventCreate


def create_event(db: Session, data: EventCreate) -> Event:
    # Duplicate name check (DB unique constraint is the safety net,
    # but checking first gives a cleaner error message)
    existing = db.query(Event).filter(Event.name == data.name).first()
    if existing:
        raise ValueError(f"An event named '{data.name}' already exists")

    event = Event(
        name=data.name,
        total_seats=data.total_seats,
        event_date=data.event_date,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def list_events(
    db: Session,
    upcoming_only: bool = False,
    sort_by_date: bool = True,
) -> List[Event]:
    query = db.query(Event)

    if upcoming_only:
        now = datetime.now(timezone.utc)
        query = query.filter(Event.event_date > now)

    if sort_by_date:
        query = query.order_by(Event.event_date.asc())

    return query.all()


def get_event(db: Session, event_id: str) -> Optional[Event]:
    return db.query(Event).filter(Event.id == event_id).first()
