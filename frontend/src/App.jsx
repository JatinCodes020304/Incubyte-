import { useCallback, useEffect, useMemo, useState } from "react";
import { eventQuery, getToken, request, setToken } from "./api.js";

const emptyEvent = {
  code: "", name: "", venue: "", category: "", starts_at: "", ticket_price: "", available_seats: "",
};

function formatDate(value) {
  return new Intl.DateTimeFormat(undefined, { weekday: "short", month: "short", day: "numeric", year: "numeric", hour: "numeric", minute: "2-digit" }).format(new Date(value));
}

function AuthScreen({ onAuthenticated }) {
  const [mode, setMode] = useState("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit(event) {
    event.preventDefault(); setBusy(true); setError("");
    try {
      if (mode === "register") await request("/api/auth/register", { token: null, method: "POST", body: JSON.stringify({ email, password }) });
      const result = await request("/api/auth/login", { token: null, method: "POST", body: JSON.stringify({ email, password }) });
      setToken(result.access_token); onAuthenticated();
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  return <main className="auth-shell">
    <div className="auth-art"><div className="art-copy"><span className="eyebrow light">A good night starts here</span><h1>Make room<br />for a story.</h1><p>Find the rooms, stages, and gatherings that make your city feel alive.</p></div><div className="art-mark">G<span>•</span></div><div className="art-orbit orbit-one"/><div className="art-orbit orbit-two"/><div className="art-orbit orbit-three"/></div>
    <section className="auth-panel"><a className="brand" href="#"><span className="brand-icon">g</span> gather<span className="brand-period">.</span></a><div className="auth-form-wrap"><span className="eyebrow">YOUR NEXT PLANS</span><h2>{mode === "login" ? "Welcome back." : "Find your people."}</h2><p className="subtle">{mode === "login" ? "Sign in to see what’s happening." : "Create an account and start exploring."}</p>
      <form onSubmit={submit} className="form-stack"><label>Email address<input type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} required placeholder="you@example.com" /></label><label>Password<input type="password" autoComplete={mode === "login" ? "current-password" : "new-password"} value={password} onChange={(e) => setPassword(e.target.value)} minLength={8} required placeholder="At least 8 characters" /></label>{error && <p className="error-message" role="alert">{error}</p>}<button className="button primary full" disabled={busy}>{busy ? "One moment…" : mode === "login" ? "Sign in" : "Create account"}<span>↗</span></button></form>
      <p className="auth-switch">{mode === "login" ? "New to Gather?" : "Already have an account?"} <button onClick={() => { setMode(mode === "login" ? "register" : "login"); setError(""); }}>{mode === "login" ? "Create an account" : "Sign in"}</button></p>
    </div><p className="auth-footer">A place for the things worth showing up for.</p></section>
  </main>;
}

function EventCard({ event, isAdmin, onBook, onEdit, onDelete, onAddSeats, booked, busy }) {
  const date = new Date(event.starts_at);
  const dateParts = new Intl.DateTimeFormat(undefined, { month: "short", day: "2-digit" }).formatToParts(date);
  const month = dateParts.find((part) => part.type === "month")?.value;
  const day = dateParts.find((part) => part.type === "day")?.value;
  const soldOut = event.available_seats < 1;
  const started = date <= new Date();
  return <article className="event-card">
    <div className={`event-art art-${event.category.toLowerCase().replace(/[^a-z0-9]/g, "")}`}><span>{event.category}</span><div className="event-art-shape"/><div className="date-tile"><b>{day}</b><span>{month}</span></div></div>
    <div className="event-body"><div className="event-meta"><span>{formatDate(event.starts_at)}</span><span className="seats-pill">{soldOut ? "Sold out" : `${event.available_seats} left`}</span></div><h3>{event.name}</h3><p className="venue">⌖ &nbsp;{event.venue}</p><div className="event-bottom"><span className="price">${Number(event.ticket_price).toFixed(2)} <small>/ ticket</small></span>{isAdmin ? <div className="admin-actions"><button onClick={() => onEdit(event)} aria-label="Edit event">Edit</button><button onClick={() => onAddSeats(event)} aria-label="Add seats">+ Seats</button><button onClick={() => onDelete(event.id)} aria-label="Delete event">Delete</button></div> : <button className="button book-button" disabled={soldOut || started || booked || busy} onClick={() => onBook(event)}>{booked ? "Booked" : soldOut ? "Sold out" : started ? "Started" : busy ? "Booking…" : "Book a seat"}<span>↗</span></button>}</div></div>
  </article>;
}

function BookingList({ bookings, onCancel, busyId }) {
  if (!bookings.length) return <div className="empty-state"><span>✳</span><h3>Your calendar is open.</h3><p>When you book something, you’ll find it here.</p></div>;
  return <div className="booking-list">{bookings.map((booking) => <article className="booking-row" key={booking.id}><div className="booking-date"><b>{new Date(booking.event_starts_at).getDate()}</b><span>{new Intl.DateTimeFormat(undefined, { month: "short" }).format(new Date(booking.event_starts_at))}</span></div><div className="booking-info"><h3>{booking.event_name}</h3><p>{formatDate(booking.event_starts_at)} · {booking.tickets} {booking.tickets === 1 ? "ticket" : "tickets"} · ${Number(booking.total_price).toFixed(2)} · {booking.status}</p></div>{booking.status === "confirmed" && new Date(booking.event_starts_at) > new Date() && <button className="text-button" disabled={busyId === booking.id} onClick={() => onCancel(booking.id)}>{busyId === booking.id ? "Cancelling…" : "Cancel booking"}</button>}</article>)}</div>;
}

export default function App() {
  const [token, setSession] = useState(getToken);
  const [events, setEvents] = useState([]);
  const [bookings, setBookings] = useState([]);
  const [user, setUser] = useState(null);
  const [view, setView] = useState("events");
  const [filters, setFilters] = useState({ name: "", venue: "", category: "", start: "", end: "", min_price: "", max_price: "" });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busyId, setBusyId] = useState("");
  const [eventForm, setEventForm] = useState(null);
  const [ticketEvent, setTicketEvent] = useState(null);
  const [ticketCount, setTicketCount] = useState("1");
  const isAdmin = user?.role === "ADMIN";

  const loadEvents = useCallback(async () => {
    setLoading(true); setError("");
    try { setEvents(await eventQuery(filters)); }
    catch (err) { if (err.status === 401) { setToken(null); setSession(null); } setError(err.message); }
    finally { setLoading(false); }
  }, [filters, token]);

  const loadBookings = useCallback(async () => {
    try { setBookings(await request("/api/bookings/me")); }
    catch (err) { setError(err.message); }
  }, [token]);

  useEffect(() => {
    if (!token) { setLoading(false); return; }
    loadEvents();
    request("/api/auth/me").then(setUser).catch(() => setUser(null));
    loadBookings();
  }, [token, loadEvents, loadBookings]);

  const categories = useMemo(() => [...new Set(events.map((event) => event.category))].sort(), [events]);
  function updateFilter(key, value) {
    if ((key === "start" || key === "end") && value) {
      const date = new Date(`${value}T${key === "start" ? "00:00:00" : "23:59:59"}`);
      value = date.toISOString();
    }
    setFilters((current) => ({ ...current, [key]: value }));
  }
  function logout() { setToken(null); setSession(null); setUser(null); setEvents([]); setBookings([]); setView("events"); }

  async function book(event, count) {
    setBusyId(event.id); setError("");
    try { await request(`/api/events/${event.id}/book`, { method: "POST", body: JSON.stringify({ tickets: count }) }); setNotice("You’re on the list. Booking confirmed."); setTicketEvent(null); await Promise.all([loadEvents(), loadBookings()]); }
    catch (err) { setError(err.message); }
    finally { setBusyId(""); }
  }

  async function confirmBooking(e) {
    e.preventDefault();
    const count = Number(ticketCount);
    if (!Number.isInteger(count) || count < 1 || count > ticketEvent.available_seats) return;
    await book(ticketEvent, count);
  }

  async function cancelBooking(id) {
    setBusyId(id); setError("");
    try { await request(`/api/bookings/${id}/cancel`, { method: "POST" }); setNotice("Booking cancelled and seats returned."); await Promise.all([loadEvents(), loadBookings()]); }
    catch (err) { setError(err.message); }
    finally { setBusyId(""); }
  }

  async function deleteEvent(id) {
    if (!window.confirm("Delete this event?")) return;
    try { await request(`/api/events/${id}`, { method: "DELETE" }); setNotice("Event removed."); await loadEvents(); }
    catch (err) { setError(err.message); }
  }

  async function addSeats(event) {
    const seats = Number(window.prompt(`How many seats should be added to ${event.name}?`, "10"));
    if (!Number.isInteger(seats) || seats < 1) return;
    try { await request(`/api/events/${event.id}/add-seats`, { method: "POST", body: JSON.stringify({ seats }) }); setNotice(`${seats} seats added.`); await loadEvents(); }
    catch (err) { setError(err.message); }
  }

  function editEvent(event) {
    setEventForm({ ...event, starts_at: new Date(event.starts_at).toISOString().slice(0, 16) });
  }

  async function saveEvent(e) {
    e.preventDefault();
    const editing = Boolean(eventForm.id);
    const body = { ...eventForm, starts_at: new Date(eventForm.starts_at).toISOString(), ticket_price: Number(eventForm.ticket_price), available_seats: Number(eventForm.available_seats) };
    delete body.id;
    try { await request(editing ? `/api/events/${eventForm.id}` : "/api/events", { method: editing ? "PUT" : "POST", body: JSON.stringify(body) }); setEventForm(null); setNotice(editing ? "Event updated." : "Event published."); await loadEvents(); }
    catch (err) { setError(err.message); }
  }

  if (!token) return <AuthScreen onAuthenticated={() => { setSession(getToken()); setView("events"); }} />;

  return <div className="app-shell bg-paper text-ink"><header className="topbar"><a className="brand" href="#" onClick={() => setView("events")}><span className="brand-icon">g</span> gather<span className="brand-period">.</span></a><nav className="main-nav"><button className={view === "events" ? "active" : ""} onClick={() => setView("events")}>Discover</button><button className={view === "bookings" ? "active" : ""} onClick={() => { setView("bookings"); loadBookings(); }}>My bookings</button>{isAdmin && <button className={view === "admin" ? "active" : ""} onClick={() => setView("admin")}>Manage events</button>}</nav><div className="account-nav"><span className="avatar">{user?.email?.[0]?.toUpperCase() || "G"}</span><span className="account-email">{user?.email}</span><button className="signout" onClick={logout}>Sign out</button></div></header>
    <main className="page-content"><section className="hero"><div><span className="eyebrow">YOUR CITY, YOUR PEOPLE</span><h1>Good things<br className="mobile-break" /> are <em>happening.</em></h1><p>Little rooms. Big feelings. Find the next thing worth showing up for.</p></div><div className="hero-stamp"><span>✳</span><b>Make<br />a night<br />of it.</b></div><div className="hero-sun"/></section>
      {error && <div className="alert error-message" role="alert">{error}<button onClick={() => setError("")}>×</button></div>}{notice && <div className="alert success-message" role="status">{notice}<button onClick={() => setNotice("")}>×</button></div>}
      {view === "bookings" ? <section className="section-block"><div className="section-heading"><div><span className="eyebrow">YOUR PLANS</span><h2>My bookings</h2></div></div><BookingList bookings={bookings} onCancel={cancelBooking} busyId={busyId} /></section> : <>
        {view === "admin" && isAdmin && <section className="section-block admin-banner"><div><span className="eyebrow">FOR THE ORGANIZERS</span><h2>Manage your events</h2><p>Create, edit, update capacity, or remove an event.</p></div><button className="button primary" onClick={() => setEventForm({ ...emptyEvent })}>+ New event</button></section>}
        <section className="section-block discover-block"><div className="section-heading"><div><span className="eyebrow">A FEW GOOD OPTIONS</span><h2>{view === "admin" ? "Published events" : "On the calendar"}<span className="result-count">{events.length.toString().padStart(2, "0")}</span></h2></div><button className="text-button refresh" onClick={loadEvents}>↻ Refresh</button></div>
          <div className="filters"><label className="search-field"><span>⌕</span><input value={filters.name} onChange={(e) => updateFilter("name", e.target.value)} placeholder="Search events" aria-label="Search events" /></label><label><span>Category</span><select value={filters.category} onChange={(e) => updateFilter("category", e.target.value)}><option value="">All categories</option>{categories.map((category) => <option key={category}>{category}</option>)}</select></label><label><span>Venue</span><input value={filters.venue} onChange={(e) => updateFilter("venue", e.target.value)} placeholder="Any venue" /></label><div className="price-filter"><label><span>Min $</span><input type="number" min="0" value={filters.min_price} onChange={(e) => updateFilter("min_price", e.target.value)} placeholder="0" /></label><label><span>Max $</span><input type="number" min="0" value={filters.max_price} onChange={(e) => updateFilter("max_price", e.target.value)} placeholder="Any" /></label></div><label><span>From date</span><input type="date" value={filters.start ? new Date(filters.start).toLocaleDateString("en-CA") : ""} onChange={(e) => updateFilter("start", e.target.value)} /></label><label><span>To date</span><input type="date" value={filters.end ? new Date(filters.end).toLocaleDateString("en-CA") : ""} onChange={(e) => updateFilter("end", e.target.value)} /></label><button className="clear-filters" onClick={() => setFilters({ name: "", venue: "", category: "", start: "", end: "", min_price: "", max_price: "" })}>Clear</button></div>
          {loading ? <div className="loading-state"><span className="loader"/> Finding the good stuff…</div> : events.length ? <div className="event-grid">{events.map((event) => <EventCard key={event.id} event={event} isAdmin={isAdmin && view === "admin"} booked={bookings.some((booking) => booking.event_id === event.id && booking.status === "confirmed")} busy={busyId === event.id} onBook={(selected) => { setTicketEvent(selected); setTicketCount("1"); }} onEdit={editEvent} onDelete={deleteEvent} onAddSeats={addSeats} />)}</div> : <div className="empty-state"><span>✳</span><h3>No events found.</h3><p>Try a different filter or check back soon.</p></div>}
        </section>
      </>}
      <footer className="site-footer"><span>gather<span className="brand-period">.</span></span><span>Go where the good stuff happens.</span><span>Made for getting together&nbsp; ✳</span></footer>
    </main>
    {eventForm && <div className="modal-backdrop" onMouseDown={(e) => { if (e.target === e.currentTarget) setEventForm(null); }}><form className="event-modal" onSubmit={saveEvent}><button type="button" className="modal-close" onClick={() => setEventForm(null)}>×</button><span className="eyebrow">EVENT DETAILS</span><h2>{eventForm.id ? "Edit event" : "Create an event"}</h2><label>Event name<input required maxLength="200" value={eventForm.name} onChange={(e) => setEventForm({ ...eventForm, name: e.target.value })} /></label><div className="form-columns"><label>Event code<input required maxLength="64" value={eventForm.code} onChange={(e) => setEventForm({ ...eventForm, code: e.target.value })} /></label><label>Category<input required maxLength="80" value={eventForm.category} onChange={(e) => setEventForm({ ...eventForm, category: e.target.value })} /></label></div><label>Venue<input required maxLength="200" value={eventForm.venue} onChange={(e) => setEventForm({ ...eventForm, venue: e.target.value })} /></label><label>Date and time<input required type="datetime-local" value={eventForm.starts_at} onChange={(e) => setEventForm({ ...eventForm, starts_at: e.target.value })} /></label><div className="form-columns"><label>Ticket price ($)<input required type="number" min="0" step="0.01" value={eventForm.ticket_price} onChange={(e) => setEventForm({ ...eventForm, ticket_price: e.target.value })} /></label><label>Available seats<input required type="number" min="0" step="1" value={eventForm.available_seats} onChange={(e) => setEventForm({ ...eventForm, available_seats: e.target.value })} /></label></div>{error && <p className="error-message">{error}</p>}<button className="button primary full">{eventForm.id ? "Save changes" : "Publish event"}<span>↗</span></button></form></div>}
    {ticketEvent && <div className="modal-backdrop" onMouseDown={(e) => { if (e.target === e.currentTarget) setTicketEvent(null); }}><form className="event-modal ticket-modal" onSubmit={confirmBooking}><button type="button" className="modal-close" onClick={() => setTicketEvent(null)}>×</button><span className="eyebrow">MAKE IT A NIGHT</span><h2>{ticketEvent.name}</h2><p className="subtle">{formatDate(ticketEvent.starts_at)} · {ticketEvent.venue}</p><label>Number of tickets<input autoFocus required type="number" min="1" max={ticketEvent.available_seats} step="1" value={ticketCount} onChange={(e) => setTicketCount(e.target.value)} /></label><p className="ticket-total">Total <b>${(Number(ticketCount || 0) * Number(ticketEvent.ticket_price)).toFixed(2)}</b></p>{error && <p className="error-message">{error}</p>}<button className="button primary full" disabled={busyId === ticketEvent.id || !Number.isInteger(Number(ticketCount)) || Number(ticketCount) < 1 || Number(ticketCount) > ticketEvent.available_seats}>Confirm booking<span>↗</span></button></form></div>}
  </div>;
}
