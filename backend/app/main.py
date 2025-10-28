from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from sqlmodel import Session, select
import secrets
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from app.database import init_db, get_session
from app.ai import router as ai_router
from app.models import Event, User
from app.schemas import EventCreate, AdminLogin, AdminEventCreate, SolutionUpdate
from datetime import datetime, timedelta

app = FastAPI(title="Zadane AI")

security = HTTPBasic()

# ✅ Stały admin (na początek)
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "chujdupa123!@#"  # W produkcji użyj hashowanego hasła!

app.mount("/static", StaticFiles(directory="app/static"), name="static")


@app.get("/", response_class=FileResponse)
async def read_index():
    return FileResponse("app/static/index.html")


@app.get("/popos", response_class=FileResponse)
async def read_admin():
    return FileResponse("app/static/admin.html")


def verify_admin(credentials: HTTPBasicCredentials = Depends(security)):
    correct_username = secrets.compare_digest(credentials.username, ADMIN_USERNAME)
    correct_password = secrets.compare_digest(credentials.password, ADMIN_PASSWORD)

    if not (correct_username and correct_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid admin credentials",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username


@app.on_event("startup")
def startup_event():
    init_db()


# ✅ PUBLICZNE ENDPOINTY (bez logowania) - MUSZĄ BYĆ PRZED AI ROUTER

@app.get("/api/events")
def get_public_events(session: Session = Depends(get_session)):
    """Pobiera tylko publiczne eventy"""
    events = session.exec(select(Event).where(Event.is_public == True)).all()
    print(f"DEBUG: Returning {len(events)} public events")
    for event in events:
        print(f"DEBUG: Public event: {event.title} on {event.date}")
    return events


# ZMIENIŁEM ŚCIEŻKĘ - range-events zamiast events/range
@app.get("/api/range-events")
def get_events_by_date_range(
        start_date: str,
        end_date: str,
        session: Session = Depends(get_session)
):
    """Pobiera PUBLICZNE eventy z zakresu dat - POPRAWIONA WERSJA"""
    print(f"🚨 🚨 🚨 RANGE ENDPOINT CALLED! start_date={start_date}, end_date={end_date}")

    try:
        # Pobierz WSZYSTKIE eventy
        all_events = session.exec(select(Event)).all()
        print(f"🚨 Total events in DB: {len(all_events)}")

        # Debug wszystkie eventy
        for event in all_events:
            print(f"📋 EVENT: '{event.title}' on {event.date}, public: {event.is_public}")

        # Filtruj ręcznie
        filtered_events = []
        for event in all_events:
            if not event.is_public:
                continue

            event_date_str = str(event.date)
            print(f"🔍 Checking: '{event.title}' on {event_date_str}")

            if start_date <= event_date_str <= end_date:
                filtered_events.append(event)
                print(f"✅ ✅ ✅ ADDED TO RESULT: '{event.title}' on {event_date_str}")

        print(f"🚨 🚨 🚨 FINAL RESULT: {len(filtered_events)} events")
        return filtered_events

    except Exception as e:
        print(f"🚨 ERROR: {e}")
        import traceback
        print(f"🚨 TRACEBACK: {traceback.format_exc()}")
        return []


# ZMIENIŁEM ŚCIEŻKĘ - test-events zamiast events/test-range
@app.get("/api/test-events")
def test_range(session: Session = Depends(get_session)):
    """Testowy endpoint"""
    print(f"🎯 TEST ENDPOINT CALLED!")

    events = session.exec(select(Event).where(Event.is_public == True)).all()
    print(f"🎯 Found {len(events)} public events")

    for event in events:
        print(f"🎯 Event: {event.title} on {event.date}")

    return events


# TEN ENDPOINT MUSI BYĆ NA SAMYM DOLE PRZED AI ROUTER
@app.get("/api/events/{subject}")
def get_events_by_subject(subject: str, session: Session = Depends(get_session)):
    """Pobiera publiczne eventy z danego przedmiotu"""
    print(f"📚 Events by subject: {subject}")
    events = session.exec(
        select(Event).where(
            (Event.subject == subject) & (Event.is_public == True)
        )
    ).all()
    return events


# ✅ ADMIN ENDPOINTY (wymagają logowania)
@app.get("/admin/events")
def get_all_events(
        session: Session = Depends(get_session),
        username: str = Depends(verify_admin)
):
    """Pobiera WSZYSTKIE eventy (tylko admin)"""
    events = session.exec(select(Event)).all()
    return events


@app.post("/admin/events")
def create_event_admin(
        event: AdminEventCreate,
        session: Session = Depends(get_session),
        username: str = Depends(verify_admin)
):
    """Tworzy nowy event (tylko admin)"""
    db_event = Event(**event.dict())
    session.add(db_event)
    session.commit()
    session.refresh(db_event)
    return {"message": "Event created", "event": db_event}


@app.delete("/admin/events/{event_id}")
def delete_event_admin(
        event_id: int,
        session: Session = Depends(get_session),
        username: str = Depends(verify_admin)
):
    """Usuwa event (tylko admin)"""
    event = session.get(Event, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    session.delete(event)
    session.commit()
    return {"message": "Event deleted"}


# DEBUG ENDPOINTS
@app.get("/debug/events")
def debug_events(session: Session = Depends(get_session)):
    """Endpoint do debugowania - pokazuje WSZYSTKIE eventy"""
    events = session.exec(select(Event)).all()
    return {
        "total_events": len(events),
        "events": [
            {
                "id": e.id,
                "title": e.title,
                "date": str(e.date),
                "is_public": e.is_public,
                "subject": e.subject
            }
            for e in events
        ]
    }


@app.get("/debug/postgres-events")
def debug_postgres_events(session: Session = Depends(get_session)):
    """Endpoint do debugowania eventów w PostgreSQL"""
    from sqlalchemy import text

    result = session.exec(text("""
        SELECT id, title, date, is_public, 
               pg_typeof(date) as date_type,
               date::date as date_only
        FROM event 
        LIMIT 10
    """))

    events_data = []
    for row in result:
        events_data.append({
            'id': row[0],
            'title': row[1],
            'date': row[2],
            'is_public': row[3],
            'date_type': row[4],
            'date_only': row[5]
        })

    return {
        "postgres_events_debug": events_data
    }


# main.py - dodaj te endpointy

@app.patch("/admin/events/{event_id}/solution")
def update_event_solution(
        event_id: int,
        solution: SolutionUpdate,
        session: Session = Depends(get_session),
        username: str = Depends(verify_admin)
):
    """Aktualizuje rozwiązanie dla eventu"""
    event = session.get(Event, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    event.has_solution = solution.has_solution
    event.solution_content = solution.solution_content
    event.solution_file_url = solution.solution_file_url

    session.add(event)
    session.commit()
    session.refresh(event)

    return {"message": "Solution updated", "event": event}


@app.get("/api/events/{event_id}/solution")
def get_event_solution(
        event_id: int,
        session: Session = Depends(get_session)
):
    """Pobiera rozwiązanie dla eventu (publiczne)"""
    event = session.get(Event, event_id)
    if not event or not event.is_public:
        raise HTTPException(status_code=404, detail="Event not found")

    if not event.has_solution:
        raise HTTPException(status_code=404, detail="No solution available")

    return {
        "has_solution": event.has_solution,
        "solution_content": event.solution_content,
        "solution_file_url": event.solution_file_url
    }


@app.get("/debug/range-test")
def debug_range_test(
        start_date: str = "2025-10-27",
        end_date: str = "2025-10-27",
        session: Session = Depends(get_session)
):
    """Testuje konkretny zakres dat"""
    print(f"🧪 TESTING RANGE: {start_date} to {end_date}")

    from sqlalchemy import text
    query = text("""
        SELECT id, title, date, is_public 
        FROM event 
        WHERE date = :target_date
    """)

    result = session.exec(query.params(target_date=start_date))
    events = result.all()

    return {
        "test_date": start_date,
        "found_events": [
            {
                "id": e.id,
                "title": e.title,
                "date": str(e.date),
                "is_public": e.is_public
            }
            for e in events
        ]
    }


# ✅ AI endpointy (publiczne) - NA SAMYM KOŃCU
app.include_router(ai_router)