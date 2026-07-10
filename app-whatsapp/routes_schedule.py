from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List
from datetime import datetime, timezone
from database import get_db
import models
import auth

router = APIRouter(prefix="/schedule", tags=["Agendamento"])


class ScheduleCreate(BaseModel):
    title: str
    content: str
    contact_ids: List[int]
    scheduled_at: str


class ScheduleResponse(BaseModel):
    id: int
    title: str
    content: str
    contact_ids: str
    scheduled_at: datetime
    status: str
    total_contacts: int
    sent_count: int
    created_at: datetime
    executed_at: datetime | None = None

    class Config:
        from_attributes = True


@router.get("/", response_model=List[ScheduleResponse])
def list_scheduled(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    return db.query(models.ScheduledMessage).filter(
        models.ScheduledMessage.user_id == current_user.id
    ).order_by(models.ScheduledMessage.scheduled_at.desc()).all()


@router.post("/", response_model=ScheduleResponse)
def create_schedule(
    data: ScheduleCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    print(f"📥 Recebido agendamento: {data}")
    
    if not data.contact_ids:
        raise HTTPException(status_code=400, detail="Selecione pelo menos 1 contato")
    
    contacts = db.query(models.Contact).filter(
        models.Contact.id.in_(data.contact_ids),
        models.Contact.user_id == current_user.id
    ).all()
    
    if len(contacts) != len(data.contact_ids):
        raise HTTPException(status_code=400, detail="Alguns contatos nao pertencem a voce")
    
    if current_user.credits < len(contacts):
        raise HTTPException(
            status_code=402,
            detail=f"Creditos insuficientes. Voce tem {current_user.credits} e precisa de {len(contacts)}"
        )
    
    # Converte string de data ISO (ex: "2026-07-09T23:20:00.000Z") para datetime UTC
    try:
        s = data.scheduled_at.strip()
        if s.endswith("Z"):
            s = s.replace("Z", "+00:00")
        dt = datetime.fromisoformat(s)
        
        if dt.tzinfo is not None:
            scheduled_at = dt.astimezone(timezone.utc).replace(tzinfo=None)
        else:
            scheduled_at = dt
        
        print(f"📅 Horario convertido para UTC: {scheduled_at}")
    except Exception as e:
        print(f"❌ Erro ao converter data: {e}")
        raise HTTPException(status_code=400, detail=f"Data invalida: {e}")
    
    now_utc = datetime.utcnow()
    if scheduled_at <= now_utc:
        print(f"❌ Data no passado. Agora UTC: {now_utc}, Agendado UTC: {scheduled_at}")
        raise HTTPException(status_code=400, detail="A data deve ser no futuro")
    
    schedule = models.ScheduledMessage(
        title=data.title,
        content=data.content,
        contact_ids=",".join(map(str, data.contact_ids)),
        scheduled_at=scheduled_at,
        total_contacts=len(contacts),
        user_id=current_user.id
    )
    db.add(schedule)
    db.commit()
    db.refresh(schedule)
    print(f"✅ Agendamento criado com ID {schedule.id}")
    return schedule


@router.delete("/{schedule_id}")
def cancel_schedule(
    schedule_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    schedule = db.query(models.ScheduledMessage).filter(
        models.ScheduledMessage.id == schedule_id,
        models.ScheduledMessage.user_id == current_user.id
    ).first()

    if not schedule:
        raise HTTPException(status_code=404, detail="Agendamento nao encontrado")
    
    if schedule.status != "pending":
        raise HTTPException(status_code=400, detail="So agendamentos pendentes podem ser cancelados")

    schedule.status = "cancelled"
    db.commit()
    return {"message": "Agendamento cancelado com sucesso"}