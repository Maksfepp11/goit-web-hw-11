import os
from fastapi_mail import ConnectionConfig, FastMail, MessageSchema, MessageType
from cloudinary.uploader import upload
import cloudinary
from dotenv import load_dotenv
from datetime import datetime, timedelta
from jose import jwt

load_dotenv()
SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = os.getenv("ALGORITHM")

conf = ConnectionConfig(
    MAIL_USERNAME=os.getenv("MAIL_USERNAME"),
    MAIL_PASSWORD=os.getenv("MAIL_PASSWORD"),
    MAIL_FROM=os.getenv("MAIL_FROM"),
    MAIL_PORT=int(os.getenv("MAIL_PORT")),
    MAIL_SERVER=os.getenv("MAIL_SERVER"),
    MAIL_FROM_NAME="Contacts App",
    MAIL_STARTTLS=False,
    MAIL_SSL_TLS=True,
    USE_CREDENTIALS=True,
    VALIDATE_CERTS=True,
    TEMPLATE_FOLDER='templates',
)

async def send_email(email: str, username: str, host: str):
    message = MessageSchema(
        subject="Confirm your email",
        recipients=[email],
        body=f"Hi {username}, confirm your email here: {host}verify/{email}",
        subtype=MessageType.plain
    )
    fm = FastMail(conf)
    await fm.send_message(message)

def upload_avatar(file, public_id):
    cloudinary.config(
        cloud_name=os.getenv("CLOUDINARY_NAME"),
        api_key=os.getenv("CLOUDINARY_API_KEY"),
        api_secret=os.getenv("CLOUDINARY_API_SECRET"),
        secure=True
    )
    r = upload(file, public_id=public_id, overwrite=True)
    return r.get('url')

def create_email_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=1) # Токен на пошту живе 24 години
    to_encode.update({"iat": datetime.utcnow(), "exp": expire, "scope": "email_verification"})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)