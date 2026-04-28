from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware

from db import Base, engine
from routes_upload import router

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Upload Service")

app.include_router(router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}

import threading
import time

from db import SessionLocal
from services_cleanup import cleanup_stale_uploads


def cleanup_worker():
    while True:
        db = SessionLocal()
        try:
            cleanup_stale_uploads(db)
        finally:
            db.close()

        time.sleep(60)  # run every 60 seconds


@app.on_event("startup")
def start_cleanup():
    thread = threading.Thread(target=cleanup_worker, daemon=True)
    thread.start()