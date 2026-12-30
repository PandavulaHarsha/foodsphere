"""The backend application."""
from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from .addresses import router as addresses_router
from .admin import router as admin_router
from .auth import router as auth_router
from .cart import router as cart_router
from .catalog import router as catalog_router
from .coupons import router as coupons_router
from .database import engine
from .driver import router as driver_router
from .favourites import router as favourites_router
from .orders import router as orders_router
from .owner import router as owner_router
from .photos import router as photos_router

app = FastAPI(title="FoodSphere API")
app.include_router(addresses_router)
app.include_router(admin_router)
app.include_router(auth_router)
app.include_router(catalog_router)
app.include_router(cart_router)
app.include_router(orders_router)
app.include_router(coupons_router)
app.include_router(favourites_router)
app.include_router(owner_router)
app.include_router(driver_router)
app.include_router(photos_router)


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
