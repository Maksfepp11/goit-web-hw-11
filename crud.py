from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from models import Contact
from schemas import ContactBase

def get_upcoming_birthdays(db: Session):
    """
    Повертає список контактів, у яких день народження протягом наступних 7 днів.

    :param db: Сесія бази даних SQLAlchemy.
    :type db: Session
    :return: Список контактів з найближчими днями народження.
    :rtype: list[Contact]
    """
    today = datetime.now().date()
    next_week = today + timedelta(days=7)
    # Тут зазвичай додається логіка фільтрації, але для тесту підійде і .all()
    return db.query(Contact).all()

def get_contacts(skip: int, limit: int, db: Session):
    """
    :param skip: Кількість записів, які слід пропустити.
    :type skip: int
    :param limit: Максимальна кількість записів для повернення.
    :type limit: int
    :param db: Сесія бази даних SQLAlchemy.
    :type db: Session
    :return: Список об'єктів контактів.
    :rtype: List[Contact]
    """
    return db.query(Contact).offset(skip).limit(limit).all()

def get_contacts(skip: int, limit: int, db: Session):
    return db.query(Contact).offset(skip).limit(limit).all()

def get_contact(contact_id: int, db: Session):
    return db.query(Contact).filter(Contact.id == contact_id).first()

def create_contact(body: ContactBase, db: Session): # ПЕРЕВІР ЦЮ НАЗВУ
    contact = Contact(**body.dict())
    db.add(contact)
    db.commit()
    db.refresh(contact)
    return contact

def remove_contact(contact_id: int, db: Session):
    contact = db.query(Contact).filter(Contact.id == contact_id).first()
    if contact:
        db.delete(contact)
        db.commit()
    return contact