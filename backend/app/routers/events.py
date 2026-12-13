from datetime import datetime, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Booking, Event, User
from app.schemas import AddSeatsRequest, EventInput, EventResponse
from app.security import admin_user, current_user

router = APIRouter(prefix="/api/events", tags=["events"])


def _event_or_404(db: Session, event_id: str) -> Event:
    event = db.get(Event, event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")
    return event


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


@router.post("", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
def create_event(payload: EventInput, db: Session = Depends(get_db), _: User = Depends(admin_user)) -> Event:
    event = Event(**payload.model_dump())
    db.add(event)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Event code already exists") from exc
    db.refresh(event)
    return event


@router.get("", response_model=list[EventResponse])
def list_events(db: Session = Depends(get_db), _: User = Depends(current_user)) -> list[Event]:
    now = datetime.now(timezone.utc)
    return list(db.query(Event).filter(Event.starts_at > now).order_by(Event.starts_at).all())


@router.get("/search", response_model=list[EventResponse])
def search_events(
    name: str | None = None,
    venue: str | None = None,
    category: str | None = None,
    start: datetime | None = None,
    end: datetime | None = None,
    min_price: Decimal | None = Query(default=None, ge=0),
    max_price: Decimal | None = Query(default=None, ge=0),
    db: Session = Depends(get_db),
    _: User = Depends(current_user),
) -> list[Event]:
    now = datetime.now(timezone.utc)
    query = db.query(Event).filter(Event.starts_at > now)
    for column, value in ((Event.name, name), (Event.venue, venue), (Event.category, category)):
        if value:
            query = query.filter(column.ilike(f"%{value}%"))
    if start is not None:
        query = query.filter(Event.starts_at >= _utc(start))
    if end is not None:
        query = query.filter(Event.starts_at <= _utc(end))
    if min_price is not None:
        query = query.filter(Event.ticket_price >= min_price)
    if max_price is not None:
        query = query.filter(Event.ticket_price <= max_price)
    return list(query.order_by(Event.starts_at).all())


@router.put("/{event_id}", response_model=EventResponse)
def update_event(event_id: str, payload: EventInput, db: Session = Depends(get_db), _: User = Depends(admin_user)) -> Event:
    event = _event_or_404(db, event_id)
    for key, value in payload.model_dump().items():
        setattr(event, key, value)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Event code already exists") from exc
    db.refresh(event)
    return event


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_event(event_id: str, db: Session = Depends(get_db), _: User = Depends(admin_user)) -> Response:
    event = _event_or_404(db, event_id)
    if db.query(Booking).filter(Booking.event_id == event_id).first() is not None:
        raise HTTPException(status_code=409, detail="Event has bookings and cannot be deleted")
    db.delete(event)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Event has bookings and cannot be deleted") from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{event_id}/add-seats", response_model=EventResponse)
def add_seats(event_id: str, payload: AddSeatsRequest, db: Session = Depends(get_db), _: User = Depends(admin_user)) -> Event:
    _event_or_404(db, event_id)
    db.execute(update(Event).where(Event.id == event_id).values(available_seats=Event.available_seats + payload.seats))
    db.commit()
    return _event_or_404(db, event_id)
