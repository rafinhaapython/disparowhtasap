from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from typing import List
from database import get_db
import models
import schemas
import auth
import pandas as pd
import io

router = APIRouter(prefix="/contacts", tags=["Contatos"])


# ---------- LISTAR CONTATOS DO USUARIO ----------
@router.get("/", response_model=List[schemas.ContactResponse])
def list_contacts(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    return db.query(models.Contact).filter(
        models.Contact.user_id == current_user.id
    ).all()


# ---------- CADASTRAR CONTATO MANUAL ----------
@router.post("/", response_model=schemas.ContactResponse)
def create_contact(
    data: schemas.ContactCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    contact = models.Contact(
        name=data.name,
        phone=data.phone,
        user_id=current_user.id
    )
    db.add(contact)
    db.commit()
    db.refresh(contact)
    return contact


# ---------- IMPORTAR CONTATOS VIA CSV/EXCEL ----------
@router.post("/import")
async def import_contacts(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    if not file.filename.endswith((".csv", ".xlsx", ".xls")):
        raise HTTPException(status_code=400, detail="Envie um arquivo CSV ou Excel")

    contents = await file.read()

    try:
        if file.filename.endswith(".csv"):
            df = pd.read_csv(io.BytesIO(contents))
        else:
            df = pd.read_excel(io.BytesIO(contents))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Erro ao ler arquivo: {str(e)}")

    # O arquivo precisa ter as colunas "name" e "phone"
    if "name" not in df.columns or "phone" not in df.columns:
        raise HTTPException(
            status_code=400,
            detail="Arquivo precisa ter as colunas: name e phone"
        )

    total_importados = 0
    for _, row in df.iterrows():
        try:
            contact = models.Contact(
                name=str(row["name"]),
                phone=str(row["phone"]),
                user_id=current_user.id
            )
            db.add(contact)
            total_importados += 1
        except Exception:
            continue

    db.commit()

    return {
        "message": f"{total_importados} contatos importados com sucesso!",
        "total": total_importados
    }


# ---------- DELETAR CONTATO ----------
@router.delete("/{contact_id}")
def delete_contact(
    contact_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    contact = db.query(models.Contact).filter(
        models.Contact.id == contact_id,
        models.Contact.user_id == current_user.id
    ).first()

    if not contact:
        raise HTTPException(status_code=404, detail="Contato nao encontrado")

    db.delete(contact)
    db.commit()
    return {"message": "Contato deletado com sucesso"}