from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from database import get_db
import models
import schemas
import auth

router = APIRouter(prefix="/admin", tags=["Admin"])


# ---------- LISTAR TODOS OS USUARIOS ----------
@router.get("/users", response_model=List[schemas.AdminUserView])
def list_users(
    db: Session = Depends(get_db),
    admin: models.User = Depends(auth.get_current_admin)
):
    return db.query(models.User).filter(models.User.is_admin == False).all()


# ---------- ADICIONAR CREDITOS PARA UM USUARIO ----------
@router.post("/add-credits")
def add_credits(
    data: schemas.AddCreditsRequest,
    db: Session = Depends(get_db),
    admin: models.User = Depends(auth.get_current_admin)
):
    user = db.query(models.User).filter(models.User.id == data.user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="Usuario nao encontrado")

    user.credits += data.amount
    db.commit()
    db.refresh(user)

    return {
        "message": f"{data.amount} creditos adicionados com sucesso",
        "user_id": user.id,
        "novos_creditos": user.credits
    }


# ---------- REMOVER CREDITOS ----------
@router.post("/remove-credits")
def remove_credits(
    data: schemas.AddCreditsRequest,
    db: Session = Depends(get_db),
    admin: models.User = Depends(auth.get_current_admin)
):
    user = db.query(models.User).filter(models.User.id == data.user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="Usuario nao encontrado")

    user.credits = max(0, user.credits - data.amount)
    db.commit()
    db.refresh(user)

    return {
        "message": f"{data.amount} creditos removidos",
        "user_id": user.id,
        "creditos_atuais": user.credits
    }


# ---------- DELETAR USUARIO ----------
@router.delete("/users/{user_id}")
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    admin: models.User = Depends(auth.get_current_admin)
):
    user = db.query(models.User).filter(models.User.id == user_id).first()

    if not user:
        raise HTTPException(status_code=404, detail="Usuario nao encontrado")

    if user.is_admin:
        raise HTTPException(status_code=400, detail="Nao e possivel deletar um admin")

    db.delete(user)
    db.commit()
    return {"message": "Usuario deletado com sucesso"}