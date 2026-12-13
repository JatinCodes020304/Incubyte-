from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import exists, select, update
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Booking, Event, User
from app.schemas import BookingRequest, BookingResponse
from app.security import current_user

router = APIRouter(prefix="/api", tags=["bookings"])


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def _response(booking: Booking, event_name: str, event_starts_at: datetime) -> BookingResponse:
    return BookingResponse(
        id=booking.id, event_id=booking.event_id, event_name=event_name,
        event_starts_at=_utc(event_starts_at),
        tickets=booking.tickets, unit_price=booking.unit_price, total_price=booking.total_price,
        booked_at=booking.booked_at, status=booking.status,
    )


@router.post("/events/{event_id}/book", response_model=BookingResponse, status_code=status.HTTP_201_CREATED)
def book_event(event_id: str, payload: BookingRequest, db: Session = Depends(get_db), user: User = Depends(current_user)) -> BookingResponse:
    now = datetime.now(timezone.utc)
    event = db.get(Event, event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")
    if _utc(event.starts_at) <= now:
        raise HTTPException(status_code=400, detail="Past events cannot be booked")
    if event.available_seats < payload.tickets:
        raise HTTPException(status_code=409, detail="Insufficient seats available")
    result = db.execute(
        update(Event)
        .where(Event.id == event_id, Event.available_seats >= payload.tickets, Event.starts_at > now)
        .values(available_seats=Event.available_seats - payload.tickets)
        .execution_options(synchronize_session=False)
    )
    if result.rowcount != 1:
        db.rollback()
        raise HTTPException(status_code=409, detail="Seats are no longer available or the event has started")
    booking = Booking(
        user_id=user.id, event_id=event.id, tickets=payload.tickets,
        unit_price=event.ticket_price, total_price=event.ticket_price * payload.tickets,
        booked_at=now, status="confirmed",
    )
    db.add(booking)
    db.commit()
    db.refresh(booking)
    return _response(booking, event.name, event.starts_at)


@router.get("/bookings/me", response_model=list[BookingResponse])
def my_bookings(db: Session = Depends(get_db), user: User = Depends(current_user)) -> list[BookingResponse]:
    rows = db.execute(
        select(Booking, Event.name, Event.starts_at).join(Event, Event.id == Booking.event_id)
        .where(Booking.user_id == user.id).order_by(Booking.booked_at.desc())
    ).all()
    return [
        BookingResponse(
            id=booking.id, event_id=booking.event_id, event_name=name,
            event_starts_at=_utc(starts_at), tickets=booking.tickets,
            unit_price=booking.unit_price, total_price=booking.total_price,
            booked_at=booking.booked_at, status=booking.status,
        )
        for booking, name, starts_at in rows
    ]


@router.post("/bookings/{booking_id}/cancel", response_model=BookingResponse)
def cancel_booking(booking_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)) -> BookingResponse:
    booking = db.get(Booking, booking_id)
    if booking is None:
        raise HTTPException(status_code=404, detail="Booking not found")
    if booking.user_id != user.id:
        raise HTTPException(status_code=403, detail="You can only cancel your own bookings")
    event = db.get(Event, booking.event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")
    now = datetime.now(timezone.utc)
    if _utc(event.starts_at) <= now:
        raise HTTPException(status_code=400, detail="Bookings cannot be cancelled after an event starts")
    result = db.execute(
        update(Booking).where(
            Booking.id == booking_id,
            Booking.status == "confirmed",
            exists(select(Event.id).where(Event.id == booking.event_id, Event.starts_at > now)),
        )
        .values(status="cancelled")
    )
    if result.rowcount != 1:
        db.rollback()
        raise HTTPException(status_code=409, detail="Booking has already been cancelled")
    db.execute(update(Event).where(Event.id == event.id).values(available_seats=Event.available_seats + booking.tickets))
    db.commit()
    db.refresh(booking)
    return _response(booking, event.name, event.starts_at)
