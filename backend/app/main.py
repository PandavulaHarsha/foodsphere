"""The backend application."""
from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from .database import engine

app = FastAPI(title="FoodSphere API")


@app.get("/api/health")
def health():
    """Says whether the backend and the database are working."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        database = "ok"
    except SQLAlchemyError:
        database = "down"
    return {"backend": "ok", "database": database}
