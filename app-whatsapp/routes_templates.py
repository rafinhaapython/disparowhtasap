from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List
from datetime import datetime
from database import get_db
import models
import auth

router = APIRouter(prefix="/templates", tags=["Templates"])


class TemplateCreate(BaseModel):
    title: str
    content: str


class TemplateResponse(BaseModel):
    id: int
    title: str
    content: str
    created_at: datetime

    class Config:
        from_attributes = True


@router.get("/", response_model=List[TemplateResponse])
def list_templates(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """Lista todos os templates do usuario"""
    return db.query(models.Template).filter(
        models.Template.user_id == current_user.id
    ).order_by(models.Template.created_at.desc()).all()


@router.post("/", response_model=TemplateResponse)
def create_template(
    data: TemplateCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """Cria um novo template"""
    template = models.Template(
        title=data.title,
        content=data.content,
        user_id=current_user.id
    )
    db.add(template)
    db.commit()
    db.refresh(template)
    return template


@router.put("/{template_id}", response_model=TemplateResponse)
def update_template(
    template_id: int,
    data: TemplateCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """Atualiza um template"""
    template = db.query(models.Template).filter(
        models.Template.id == template_id,
        models.Template.user_id == current_user.id
    ).first()

    if not template:
        raise HTTPException(status_code=404, detail="Template nao encontrado")

    template.title = data.title
    template.content = data.content
    db.commit()
    db.refresh(template)
    return template


@router.delete("/{template_id}")
def delete_template(
    template_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """Deleta um template"""
    template = db.query(models.Template).filter(
        models.Template.id == template_id,
        models.Template.user_id == current_user.id
    ).first()

    if not template:
        raise HTTPException(status_code=404, detail="Template nao encontrado")

    db.delete(template)
    db.commit()
    return {"message": "Template deletado com sucesso"}