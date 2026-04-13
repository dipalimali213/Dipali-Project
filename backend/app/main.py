from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router as api_router
from app.core.config import get_settings
from app.db.cache import cache_manager
from app.db.mongo import mongo_manager


@asynccontextmanager
async def lifespan(_: FastAPI):
    await mongo_manager.connect()
    await cache_manager.connect()
    try:
        yield
    finally:
        await cache_manager.disconnect()
        await mongo_manager.disconnect()


def create_application() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name, lifespan=lifespan)

    # 🔥 FIX: Ensure correct origins
    origins = settings.cors_origin_list or [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://10.170.181.139:5173",
    ]

    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,   # use fixed list
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router, prefix=settings.api_v1_prefix)

    return app


app = create_application()