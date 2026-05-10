"""
Trading Analytics Dashboard API
FastAPI backend для аналитики торгового бота
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os

from .routers import analytics


app = FastAPI(
    title="Trading Analytics Dashboard API",
    description="API для аналитики торговых сделок",
    version="1.0.0"
)

# CORS для доступа из браузера
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # В продакшене указать конкретный домен
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API routes
app.include_router(analytics.router)

# Путь к фронтенду
FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "../../frontend")


@app.get("/")
async def root():
    """Отдаёт главную страницу."""
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok", "service": "trading-analytics-api"}


# Статические файлы фронтенда (если нужно)
# app.mount("/static", StaticFiles(directory=os.path.join(FRONTEND_DIR, "css")), name="css")
# app.mount("/js", StaticFiles(directory=os.path.join(FRONTEND_DIR, "js")), name="js")
