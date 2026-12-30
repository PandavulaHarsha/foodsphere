"""The delivery amounts, as set by the admin."""
from sqlalchemy.orm import Session

from .models import Settings

DEFAULTS = {"delivery_fee_paise": 4000, "free_delivery_from_paise": 50000, "driver_pay_paise": 4000}


def get_settings(db: Session) -> Settings:
    """Until the admin saves a change, the starting amounts apply."""
    return db.get(Settings, 1) or Settings(id=1, **DEFAULTS)
