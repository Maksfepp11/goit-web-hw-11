from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from .models import Contact

def get_upcoming_birthdays(db: Session):
    today = datetime.now().date()
    next_week = today + timedelta(days=7)
    return db.query(Contact).all() 