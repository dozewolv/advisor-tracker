"""FastAPI application entry point.

Run locally with:  uvicorn app.main:app --reload
Interactive API documentation (Swagger UI) is served at /docs.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.db import Base, engine
from app.errors import DomainError, domain_error_handler
from app.routers import auth, groups, meetings, tasks


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Creates any missing tables on start-up. Fine for a course project; a real
    # deployment would use migrations (e.g. Alembic).
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Advisor Tracker",
    description="Öğrenci–Danışman Görüşme ve Proje Takip Sistemi (SE 342 project)",
    version="1.0.0",
    lifespan=lifespan,
)
app.add_exception_handler(DomainError, domain_error_handler)

app.include_router(auth.router)
app.include_router(groups.router)
app.include_router(meetings.router)
app.include_router(tasks.router)


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}
