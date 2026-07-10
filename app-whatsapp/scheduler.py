import asyncio
from datetime import datetime
from database import SessionLocal
import models
import whatsapp_service
import time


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


def process_scheduled_messages():
    """Verifica e envia mensagens agendadas"""
    db = SessionLocal()
    try:
        now = datetime.utcnow()
        
        # Busca agendamentos pendentes cuja hora ja passou
        pending = db.query(models.ScheduledMessage).filter(
            models.ScheduledMessage.status == "pending",
            models.ScheduledMessage.scheduled_at <= now
        ).all()
        
        for schedule in pending:
            print(f"⏰ Processando agendamento #{schedule.id}: {schedule.title}")
            
            # Marca como processando
            schedule.status = "processing"
            db.commit()
            
            # Pega o usuario
            user = db.query(models.User).filter(models.User.id == schedule.user_id).first()
            if not user or not user.whatsapp_instance:
                schedule.status = "failed"
                db.commit()
                print(f"❌ Usuario sem WhatsApp conectado")
                continue
            
            # Pega os contatos
            contact_ids = [int(x) for x in schedule.contact_ids.split(",")]
            contacts = db.query(models.Contact).filter(
                models.Contact.id.in_(contact_ids),
                models.Contact.user_id == user.id
            ).all()
            
            if not contacts:
                schedule.status = "failed"
                db.commit()
                continue
            
            enviados = 0
            for contact in contacts:
                if user.credits <= 0:
                    print(f"⚠️  Usuario sem creditos")
                    break
                
                try:
                    mensagem = replace_variables(schedule.content, contact)
                    result = whatsapp_service.send_whatsapp_message(
                        user.whatsapp_instance,
                        contact.phone,
                        mensagem
                    )
                    
                    msg = models.Message(
                        content=mensagem,
                        recipient_phone=contact.phone,
                        status="sent",
                        user_id=user.id
                    )
                    db.add(msg)
                    user.credits -= 1
                    enviados += 1
                    schedule.sent_count = enviados
                    db.commit()
                    
                    print(f"✅ Enviado para {contact.name} ({contact.phone})")
                    time.sleep(3)
                except Exception as e:
                    print(f"❌ Erro ao enviar para {contact.phone}: {e}")
            
            # Marca como concluido
            schedule.status = "sent"
            schedule.executed_at = datetime.utcnow()
            db.commit()
            print(f"🎉 Agendamento #{schedule.id} concluido: {enviados} enviados")
        
    except Exception as e:
        print(f"❌ Erro no scheduler: {e}")
    finally:
        db.close()


async def scheduler_loop():
    """Loop que roda a cada 60 segundos"""
    print("🚀 Scheduler iniciado! Verificando agendamentos a cada 60s...")
    while True:
        try:
            process_scheduled_messages()
        except Exception as e:
            print(f"❌ Erro no loop: {e}")
        await asyncio.sleep(60)  # Espera 60 segundos