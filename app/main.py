from fastapi import FastAPI

from app.database import Base, engine
from app.routers import events, registrations

# Create all tables on startup (safe to call repeatedly — skips existing tables)
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Event Registration System",
    description="Innovaxel Backend Internship Assessment — Muhammad Ans",
    version="1.0.0",
)

app.include_router(events.router)
app.include_router(registrations.router)


@app.get("/", tags=["Health"])
def root():
    return {"status": "ok", "message": "Event Registration API is running"}
