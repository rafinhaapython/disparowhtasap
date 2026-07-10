from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from database import get_db
import models
import auth
import whatsapp_service
import time
import base64

router = APIRouter(prefix="/whatsapp", tags=["WhatsApp"])


class SendMessageRequest(BaseModel):
    number: str
    text: str


class BulkSendRequest(BaseModel):
    contact_ids: List[int]
    text: str


def replace_variables(text: str, contact: models.Contact) -> str:
    """Substitui variaveis na mensagem pelos dados do contato"""
    text = text.replace("{nome}", contact.name)
    text = text.replace("{name}", contact.name)
    text = text.replace("{telefone}", contact.phone)
    text = text.replace("{phone}", contact.phone)
    primeiro_nome = contact.name.split(" ")[0] if contact.name else ""
    text = text.replace("{primeiro_nome}", primeiro_nome)
    text = text.replace("{first_name}", primeiro_nome)
    return text


@router.post("/connect")
def connect_whatsapp(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    instance_name = f"user_{current_user.id}"
    result = whatsapp_service.create_instance(instance_name)
    current_user.whatsapp_instance = instance_name
    db.commit()
    return {
        "message": "Instancia criada. Escaneie o QR Code.",
        "instance": instance_name,
        "qrcode": result
    }


@router.get("/status")
def whatsapp_status(current_user: models.User = Depends(auth.get_current_user)):
    if not current_user.whatsapp_instance:
        return {"connected": False, "message": "WhatsApp nao conectado"}
    return whatsapp_service.get_instance_status(current_user.whatsapp_instance)


@router.get("/qrcode")
def get_qrcode(current_user: models.User = Depends(auth.get_current_user)):
    if not current_user.whatsapp_instance:
        raise HTTPException(status_code=400, detail="Conecte primeiro em /whatsapp/connect")
    return whatsapp_service.get_qrcode(current_user.whatsapp_instance)


@router.post("/send")
def send_message(
    data: SendMessageRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    if current_user.credits <= 0:
        raise HTTPException(status_code=402, detail="Sem creditos. Contato: (44) 98832-4573")
    if not current_user.whatsapp_instance:
        raise HTTPException(status_code=400, detail="Conecte seu WhatsApp primeiro")

    result = whatsapp_service.send_whatsapp_message(
        current_user.whatsapp_instance, data.number, data.text
    )

    msg = models.Message(
        content=data.text,
        recipient_phone=data.number,
        status="sent",
        user_id=current_user.id
    )
    db.add(msg)
    current_user.credits -= 1
    db.commit()

    return {
        "message": "Mensagem enviada",
        "result": result,
        "creditos_restantes": current_user.credits
    }


@router.post("/bulk-send")
def bulk_send(
    data: BulkSendRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    if not current_user.whatsapp_instance:
        raise HTTPException(status_code=400, detail="Conecte seu WhatsApp primeiro")

    contacts = db.query(models.Contact).filter(
        models.Contact.id.in_(data.contact_ids),
        models.Contact.user_id == current_user.id
    ).all()

    if not contacts:
        raise HTTPException(status_code=404, detail="Nenhum contato encontrado")

    if current_user.credits < len(contacts):
        raise HTTPException(
            status_code=402,
            detail=f"Creditos insuficientes. Voce tem {current_user.credits} e precisa de {len(contacts)}"
        )

    enviados = 0
    falhas = 0
    detalhes = []
    
    for contact in contacts:
        try:
            mensagem_personalizada = replace_variables(data.text, contact)
            
            result = whatsapp_service.send_whatsapp_message(
                current_user.whatsapp_instance, 
                contact.phone, 
                mensagem_personalizada
            )
            
            sucesso = "key" in str(result)
            
            msg = models.Message(
                content=mensagem_personalizada,
                recipient_phone=contact.phone,
                status="sent" if sucesso else "failed",
                user_id=current_user.id
            )
            db.add(msg)
            
            if sucesso:
                current_user.credits -= 1
                enviados += 1
            else:
                falhas += 1
            
            detalhes.append({
                "contato": contact.name,
                "telefone": contact.phone,
                "status": "sent" if sucesso else "failed"
            })
            
            time.sleep(3)
        except Exception as e:
            falhas += 1
            detalhes.append({
                "contato": contact.name,
                "telefone": contact.phone,
                "status": "error",
                "erro": str(e)
            })

    db.commit()
    return {
        "message": f"Envio concluido: {enviados} enviados, {falhas} falhas",
        "total": len(contacts),
        "enviados": enviados,
        "falhas": falhas,
        "creditos_restantes": current_user.credits,
        "detalhes": detalhes
    }


@router.post("/send-media")
async def send_media(
    number: str = Form(...),
    caption: str = Form(""),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """Envia midia (imagem, PDF, video, audio) para um numero"""
    if current_user.credits <= 0:
        raise HTTPException(status_code=402, detail="Sem creditos. Contato: (44) 98832-4573")
    if not current_user.whatsapp_instance:
        raise HTTPException(status_code=400, detail="Conecte seu WhatsApp primeiro")

    # Le o arquivo e converte para base64
    contents = await file.read()
    media_base64 = base64.b64encode(contents).decode('utf-8')
    
    result = whatsapp_service.send_whatsapp_media(
        instance_name=current_user.whatsapp_instance,
        number=number,
        media_base64=media_base64,
        media_type=file.content_type,
        filename=file.filename,
        caption=caption
    )

    msg = models.Message(
        content=f"[MIDIA: {file.filename}] {caption}",
        recipient_phone=number,
        status="sent",
        user_id=current_user.id
    )
    db.add(msg)
    current_user.credits -= 1
    db.commit()

    return {
        "message": "Midia enviada",
        "result": result,
        "creditos_restantes": current_user.credits
    }


@router.post("/bulk-send-media")
async def bulk_send_media(
    contact_ids: str = Form(...),  # IDs separados por virgula
    caption: str = Form(""),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """Envia midia em massa para varios contatos"""
    if not current_user.whatsapp_instance:
        raise HTTPException(status_code=400, detail="Conecte seu WhatsApp primeiro")

    # Converte string de IDs em lista
    try:
        ids = [int(x.strip()) for x in contact_ids.split(",") if x.strip()]
    except:
        raise HTTPException(status_code=400, detail="IDs invalidos")

    contacts = db.query(models.Contact).filter(
        models.Contact.id.in_(ids),
        models.Contact.user_id == current_user.id
    ).all()

    if not contacts:
        raise HTTPException(status_code=404, detail="Nenhum contato encontrado")

    if current_user.credits < len(contacts):
        raise HTTPException(
            status_code=402,
            detail=f"Creditos insuficientes. Voce tem {current_user.credits} e precisa de {len(contacts)}"
        )

    # Le o arquivo uma unica vez
    contents = await file.read()
    media_base64 = base64.b64encode(contents).decode('utf-8')

    enviados = 0
    falhas = 0
    detalhes = []
    
    for contact in contacts:
        try:
            caption_personalizada = replace_variables(caption, contact)
            
            result = whatsapp_service.send_whatsapp_media(
                instance_name=current_user.whatsapp_instance,
                number=contact.phone,
                media_base64=media_base64,
                media_type=file.content_type,
                filename=file.filename,
                caption=caption_personalizada
            )
            
            sucesso = "key" in str(result)
            
            msg = models.Message(
                content=f"[MIDIA: {file.filename}] {caption_personalizada}",
                recipient_phone=contact.phone,
                status="sent" if sucesso else "failed",
                user_id=current_user.id
            )
            db.add(msg)
            
            if sucesso:
                current_user.credits -= 1
                enviados += 1
            else:
                falhas += 1
            
            detalhes.append({
                "contato": contact.name,
                "telefone": contact.phone,
                "status": "sent" if sucesso else "failed"
            })
            
            time.sleep(4)
        except Exception as e:
            falhas += 1
            detalhes.append({
                "contato": contact.name,
                "telefone": contact.phone,
                "status": "error",
                "erro": str(e)
            })

    db.commit()
    return {
        "message": f"Envio concluido: {enviados} enviados, {falhas} falhas",
        "total": len(contacts),
        "enviados": enviados,
        "falhas": falhas,
        "creditos_restantes": current_user.credits,
        "detalhes": detalhes
    }