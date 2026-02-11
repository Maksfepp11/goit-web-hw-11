import os
from fastapi import FastAPI, Depends, HTTPException, status, Query, Request, UploadFile, File
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import or_
from datetime import datetime, timedelta
from typing import List
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

import models, schemas, database, auth, services

limiter = Limiter(key_func=get_remote_address)
app = FastAPI()
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

models.Base.metadata.create_all(bind=database.engine)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/signup", response_model=schemas.UserResponse, status_code=status.HTTP_201_CREATED)
async def signup(body: schemas.UserCreate, request: Request, db: Session = Depends(database.get_db)):
    exist_user = db.query(models.User).filter(models.User.email == body.email).first()
    if exist_user:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Account already exists")
    
    new_user = models.User(
        email=body.email, 
        password=auth.get_password_hash(body.password),
        confirmed=False 
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    await services.send_email(new_user.email, new_user.email.split('@')[0], str(request.base_url))
    return new_user

@app.get("/confirm_email/{token}")
async def confirm_email(token: str, db: Session = Depends(database.get_db)):
    email = auth.get_email_from_token(token)
    user = db.query(models.User).filter(models.User.email == email).first()
    if user is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Verification error")
    if user.confirmed:
        return {"message": "Your email is already confirmed"}
    user.confirmed = True
    db.commit()
    return {"message": "Email confirmed successfully"}

@app.post("/login", response_model=schemas.Token)
def login(body: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(database.get_db)):
    user = db.query(models.User).filter(models.User.email == body.username).first()
    if user is None or not auth.verify_password(body.password, user.password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    
    # Перевірка підтвердження пошти
    if not user.confirmed:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Email not confirmed")
    
    access_token = auth.create_access_token(data={"sub": user.email})
    refresh_token = auth.create_refresh_token(data={"sub": user.email})
    user.refresh_token = refresh_token
    db.commit()
    return {"access_token": access_token, "refresh_token": refresh_token, "token_type": "bearer"}


@app.patch("/users/avatar", response_model=schemas.UserResponse)
async def update_avatar(
    file: UploadFile = File(), 
    current_user: models.User = Depends(auth.get_current_user), 
    db: Session = Depends(database.get_db)
):
    avatar_url = services.upload_avatar(file.file, current_user.email)
    current_user.avatar = avatar_url
    db.commit()
    db.refresh(current_user)
    return current_user

@app.post("/contacts/", response_model=schemas.ContactResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("5/minute") 
def create_contact(
    request: Request, 
    contact: schemas.ContactCreate, 
    db: Session = Depends(database.get_db), 
    current_user: models.User = Depends(auth.get_current_user)
):
    db_contact = models.Contact(**contact.model_dump(), user_id=current_user.id)
    db.add(db_contact)
    db.commit()
    db.refresh(db_contact)
    return db_contact

@app.get("/contacts/", response_model=List[schemas.ContactResponse])
def read_contacts(
    search: str = Query(None), 
    db: Session = Depends(database.get_db), 
    current_user: models.User = Depends(auth.get_current_user)
):
    query = db.query(models.Contact).filter(models.Contact.user_id == current_user.id)
    if search:
        query = query.filter(or_(
            models.Contact.first_name.ilike(f"%{search}%"),
            models.Contact.last_name.ilike(f"%{search}%"),
            models.Contact.email.ilike(f"%{search}%")
        ))
    return query.all()

@app.get("/contacts/birthdays/", response_model=List[schemas.ContactResponse])
def get_upcoming_birthdays(
    db: Session = Depends(database.get_db), 
    current_user: models.User = Depends(auth.get_current_user)
):
    today = datetime.now().date()
    next_week = today + timedelta(days=7)
    contacts = db.query(models.Contact).filter(models.Contact.user_id == current_user.id).all()
    
    result = []
    for c in contacts:
        try:
            bday_this_year = c.birthday.replace(year=today.year)
        except ValueError: # Для високосних років (29 лютого)
            bday_this_year = c.birthday.replace(year=today.year, day=today.day-1)
            
        if today <= bday_this_year <= next_week:
            result.append(c)
    return result

@app.get("/contacts/{contact_id}", response_model=schemas.ContactResponse)
def read_contact(
    contact_id: int, 
    db: Session = Depends(database.get_db), 
    current_user: models.User = Depends(auth.get_current_user)
):
    contact = db.query(models.Contact).filter(
        models.Contact.id == contact_id, 
        models.Contact.user_id == current_user.id
    ).first()
    
    if contact is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Contact not found")
    return contact

@app.put("/contacts/{contact_id}", response_model=schemas.ContactResponse)
def update_contact(
    contact_id: int, 
    contact_update: schemas.ContactCreate, 
    db: Session = Depends(database.get_db), 
    current_user: models.User = Depends(auth.get_current_user)
):
    db_contact = db.query(models.Contact).filter(
        models.Contact.id == contact_id, 
        models.Contact.user_id == current_user.id
    ).first()
    
    if db_contact is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Contact not found")
    
    for key, value in contact_update.model_dump().items():
        setattr(db_contact, key, value)
    
    db.commit()
    db.refresh(db_contact)
    return db_contact

@app.delete("/contacts/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_contact(
    contact_id: int, 
    db: Session = Depends(database.get_db), 
    current_user: models.User = Depends(auth.get_current_user)
):
    db_contact = db.query(models.Contact).filter(
        models.Contact.id == contact_id, 
        models.Contact.user_id == current_user.id
    ).first()
    
    if db_contact is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Contact not found")
    
    db.delete(db_contact)
    db.commit()
    return None