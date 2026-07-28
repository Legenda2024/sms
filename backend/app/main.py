import asyncio
from fastapi import FastAPI
from app.core.config import settings
from app.db.session import Base, engine
from app.api.routes import auth, devices, messages, stats
from app.services.poller import run_poller

app = FastAPI(title=settings.app_name)

Base.metadata.create_all(bind=engine)

app.include_router(auth.router, prefix=settings.api_prefix)
app.include_router(devices.router, prefix=settings.api_prefix)
app.include_router(messages.router, prefix=settings.api_prefix)
app.include_router(stats.router, prefix=settings.api_prefix)


@app.on_event("startup")
async def startup_event():
    asyncio.create_task(run_poller())


@app.get("/health")
def health():
    return {"ok": True}
