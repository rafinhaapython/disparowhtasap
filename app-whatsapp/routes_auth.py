from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from database import get_db
import models
import schemas
import auth
import email_service

router = APIRouter(prefix="/auth", tags=["Autenticação"])


# ---------- ADMIN LOGIN ----------
@router.post("/admin/login", response_model=schemas.Token)
def admin_login(data: schemas.AdminLogin, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == data.email).first()

    if not user or not user.is_admin:
        raise HTTPException(status_code=401, detail="Admin nao encontrado")

    if not auth.verify_password(data.password, user.password):
        raise HTTPException(status_code=401, detail="Senha incorreta")

    token = auth.create_access_token({"sub": str(user.id)})
    return {"access_token": token, "token_type": "bearer"}


# ---------- USUARIO: SOLICITAR CODIGO OTP ----------
@router.post("/request-code")
def request_otp(data: schemas.RequestOTP, db: Session = Depends(get_db)):
    identifier = data.identifier.strip().lower()

    user = db.query(models.User).filter(
        (models.User.email == identifier) | (models.User.phone == identifier)
    ).first()

    if not user:
        if "@" in identifier:
            user = models.User(email=identifier, credits=50)
        else:
            user = models.User(phone=identifier, credits=50)
        db.add(user)
        db.commit()
        db.refresh(user)

    code = auth.generate_otp_code()
    otp = models.OtpCode(
        identifier=identifier,
        code=code,
        expires_at=datetime.utcnow() + timedelta(minutes=10)
    )
    db.add(otp)
    db.commit()

    # Se for email, envia por email
    if "@" in identifier:
        sent = email_service.send_otp_email(identifier, code)
        if not sent:
            raise HTTPException(status_code=500, detail="Erro ao enviar email. Tente novamente.")
        return {
            "message": "Codigo enviado para seu email. Verifique sua caixa de entrada e spam."
        }
    else:
        # Se for telefone, ainda mostra debug (implementaremos SMS depois)
        return {
            "message": "Codigo gerado (envio SMS ainda nao configurado)",
            "codigo_debug": code
        }


# ---------- USUARIO: VERIFICAR CODIGO E FAZER LOGIN ----------
@router.post("/verify-code", response_model=schemas.Token)
def verify_otp(data: schemas.VerifyOTP, db: Session = Depends(get_db)):
    identifier = data.identifier.strip().lower()

    otp = db.query(models.OtpCode).filter(
        models.OtpCode.identifier == identifier,
        models.OtpCode.code == data.code,
        models.OtpCode.used == False,
        models.OtpCode.expires_at > datetime.utcnow()
    ).first()

    if not otp:
        raise HTTPException(status_code=400, detail="Codigo invalido ou expirado")

    otp.used = True
    db.commit()

    user = db.query(models.User).filter(
        (models.User.email == identifier) | (models.User.phone == identifier)
    ).first()

    if not user:
        raise HTTPException(status_code=404, detail="Usuario nao encontrado")

    user.is_verified = True
    db.commit()

    token = auth.create_access_token({"sub": str(user.id)})
    return {"access_token": token, "token_type": "bearer"}


# ---------- INFO DO USUARIO LOGADO ----------
@router.get("/me", response_model=schemas.UserResponse)
def me(current_user: models.User = Depends(auth.get_current_user)):
    return current_user