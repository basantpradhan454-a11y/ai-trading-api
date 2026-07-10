from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session
from cryptography.fernet import Fernet
import uuid, os

from database import get_db, User, EncryptedKey
from auth import hash_password, verify_password, create_token, get_current_user
from ta_engine import analyze_market
from news_engine import fetch_news
from report_engine import generate_report

# Encryption setup
RAW_KEY = os.getenv("ENCRYPTION_KEY", "")
try:
    fernet = Fernet(RAW_KEY.encode() if RAW_KEY else Fernet.generate_key())
except Exception:
    fernet = Fernet(Fernet.generate_key())

app = FastAPI(title="Elite Trading Intelligence API", version="2.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

# ─── Models ───────────────────────────────────────────────────────────────────
class UserSignup(BaseModel):
    email: str; password: str; full_name: str

class UserLogin(BaseModel):
    email: str; password: str

class AnalysisRequest(BaseModel):
    symbol: str = "BTC/USDT"; strategy: str = "Balanced"

class SaveKeyRequest(BaseModel):
    exchange: str; api_key: str; api_secret: str

# ─── Auth ─────────────────────────────────────────────────────────────────────
@app.get("/api/health")
def health():
    return {"status": "ok", "version": "2.0.0", "service": "Elite Trading Intelligence Engine"}

@app.post("/api/auth/signup")
def signup(data: UserSignup, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == data.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")
    user = User(id=str(uuid.uuid4()), email=data.email, full_name=data.full_name, hashed_password=hash_password(data.password))
    db.add(user); db.commit()
    token = create_token(user.id, user.email)
    return {"access_token": token, "token_type": "bearer", "user": {"id": user.id, "email": user.email, "full_name": user.full_name}}

@app.post("/api/auth/login")
def login(data: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email).first()
    if not user or not verify_password(data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = create_token(user.id, user.email)
    return {"access_token": token, "token_type": "bearer", "user": {"id": user.id, "email": user.email, "full_name": user.full_name}}

# ─── Core API ─────────────────────────────────────────────────────────────────
@app.post("/api/analyze")
def analyze(req: AnalysisRequest, current_user: dict = Depends(get_current_user)):
    try:
        ta = analyze_market(req.symbol)
        news = fetch_news()
        report = generate_report(req.symbol, ta, news, req.strategy)
        return report
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/news")
def get_news(current_user: dict = Depends(get_current_user)):
    try:
        return {"news": fetch_news()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/save-key")
def save_key(req: SaveKeyRequest, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    enc_key = fernet.encrypt(req.api_key.encode()).decode()
    enc_secret = fernet.encrypt(req.api_secret.encode()).decode()
    existing = db.query(EncryptedKey).filter(EncryptedKey.user_id == current_user["sub"], EncryptedKey.exchange == req.exchange).first()
    if existing:
        existing.encrypted_api_key = enc_key; existing.encrypted_api_secret = enc_secret
    else:
        db.add(EncryptedKey(id=str(uuid.uuid4()), user_id=current_user["sub"], exchange=req.exchange, encrypted_api_key=enc_key, encrypted_api_secret=enc_secret))
    db.commit()
    return {"message": f"{req.exchange} API key saved with AES-256 encryption ✓"}

@app.get("/api/my-exchanges")
def my_exchanges(current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    keys = db.query(EncryptedKey).filter(EncryptedKey.user_id == current_user["sub"]).all()
    return {"exchanges": [k.exchange for k in keys]}
