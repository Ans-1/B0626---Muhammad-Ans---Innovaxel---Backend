from datetime import datetime, timezone

from sqlalchemy import and_
from sqlalchemy.orm import Session

from app.models import Event, Registration
from app.schemas import RegistrationCreate


def register_user(db: Session, data: RegistrationCreate) -> Registration:
    """
    Register a user for an event.

    Uses SELECT FOR UPDATE to lock the event row for the duration of
    this transaction.  Any concurrent registration attempt on the same
    event will block here until we commit or roll back — this is what
    prevents overbooking even under heavy simultaneous load.
    """
    # Lock the event row — no other transaction can read-modify-write
    # this row until we're done.
    event = (
        db.query(Event)
        .filter(Event.id == data.event_id)
        .with_for_update()          # <-- the race-condition fix
        .first()
    )

    if event is None:
        raise ValueError("Event not found")

    # Check for duplicate: same user, same event, not cancelled
    duplicate = (
        db.query(Registration)
        .filter(
            and_(
                Registration.event_id == data.event_id,
                Registration.user_name == data.user_name,
                Registration.is_cancelled == False,       
            )
        )
        .first()
    )
    if duplicate:
        raise ValueError(f"'{data.user_name}' is already registered for this event")

    # Seat count is computed from live data — always accurate
    active_count = (
        db.query(Registration)
        .filter(
            Registration.event_id == data.event_id,
            Registration.is_cancelled == False,         
        )
        .count()
    )
    if active_count >= event.total_seats:
        raise ValueError("Event is full — no seats available")

    registration = Registration(
        event_id=data.event_id,
        user_name=data.user_name,
    )
    db.add(registration)
    db.commit()
    db.refresh(registration)
    return registration


def cancel_registration(db: Session, registration_id: str, user_name: str) -> Registration:
    """
    Soft-delete: flip is_cancelled to True and record the timestamp.
    The row stays in the DB — seat count updates automatically because
    available_seats counts only active (non-cancelled) registrations.
    """
    registration = (
        db.query(Registration)
        .filter(Registration.id == registration_id)
        .first()
    )

    if registration is None:
        raise ValueError("Registration not found")

    if registration.user_name != user_name:
        raise ValueError("You can only cancel your own registration")

    if registration.is_cancelled:
        raise ValueError("Registration is already cancelled")

    registration.is_cancelled = True
    registration.cancelled_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(registration)
    return registration
