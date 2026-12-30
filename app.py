from contextlib import asynccontextmanager
from datetime import datetime, timezone
from secrets import token_urlsafe
from urllib.parse import urlparse

from fastapi import FastAPI, HTTPException, Request, Depends
from fastapi.responses import RedirectResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, HttpUrl, Field
from sqlalchemy import create_engine, String, Integer, DateTime, Index, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session, sessionmaker

DATABASE_URL = "sqlite:///./urls.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

class Base(DeclarativeBase):
    pass

class ShortURL(Base):
    __tablename__ = "short_urls"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(12), unique=True, index=True, nullable=False)
    original_url: Mapped[str] = mapped_column(String(2048), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    clicks: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

Index("ix_short_urls_code", ShortURL.code, unique=True)

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    yield

app = FastAPI(title="URL Shortening Service", version="1.0.0",
              description="Shorten URLs, store them in SQLite, and redirect with HTTP 307.",
              lifespan=lifespan)
app.mount("/static", StaticFiles(directory="static"), name="static")

class URLCreate(BaseModel):
    url: HttpUrl
    custom_code: str | None = Field(default=None, min_length=3, max_length=12,
                                    pattern=r"^[A-Za-z0-9_-]+$")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def make_code(db: Session) -> str:
    # URL-safe generated token; retry on the rare collision.
    while True:
        code = token_urlsafe(6).replace("-", "").replace("_", "")[:8]
        if not db.scalar(select(ShortURL.id).where(ShortURL.code == code)):
            return code

@app.get("/", include_in_schema=False)
def dashboard():
    return FileResponse("static/index.html")

@app.post("/api/shorten", status_code=201)
def shorten(payload: URLCreate, request: Request, db: Session = Depends(get_db)):
    original = str(payload.url)
    parsed = urlparse(original)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise HTTPException(400, "Only valid HTTP/HTTPS URLs are supported.")

    code = payload.custom_code or make_code(db)
    if db.scalar(select(ShortURL.id).where(ShortURL.code == code)):
        raise HTTPException(409, "That short code is already in use.")

    record = ShortURL(code=code, original_url=original)
    db.add(record)
    db.commit()
    db.refresh(record)
    short_url = str(request.base_url).rstrip("/") + "/" + record.code
    return {"code": record.code, "short_url": short_url,
            "original_url": record.original_url, "created_at": record.created_at.isoformat(),
            "clicks": record.clicks}

@app.get("/api/urls")
def list_urls(db: Session = Depends(get_db)):
    records = db.scalars(select(ShortURL).order_by(ShortURL.created_at.desc())).all()
    return [{"code": r.code, "short_url": "/" + r.code, "original_url": r.original_url,
             "created_at": r.created_at.isoformat(), "clicks": r.clicks} for r in records]

@app.get("/api/urls/{code}")
def get_url(code: str, db: Session = Depends(get_db)):
    record = db.scalar(select(ShortURL).where(ShortURL.code == code))
    if not record:
        raise HTTPException(404, "Short URL not found.")
    return {"code": record.code, "original_url": record.original_url,
            "created_at": record.created_at.isoformat(), "clicks": record.clicks}

@app.get("/{code}", include_in_schema=False)
def redirect_short_url(code: str, db: Session = Depends(get_db)):
    # Catch-all for short codes: indexed lookup, increment counter, HTTP redirect.
    record = db.scalar(select(ShortURL).where(ShortURL.code == code))
    if not record:
        raise HTTPException(404, "Short URL not found.")
    record.clicks += 1
    db.commit()
    return RedirectResponse(url=record.original_url, status_code=307)
