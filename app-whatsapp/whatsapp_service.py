import httpx

EVO_URL = "http://localhost:8080"
EVO_KEY = "minha_chave_secreta_123"

headers = {
    "apikey": EVO_KEY,
    "Content-Type": "application/json"
}


def create_instance(instance_name: str):
    url = f"{EVO_URL}/instance/create"
    payload = {
        "instanceName": instance_name,
        "qrcode": True,
        "integration": "WHATSAPP-BAILEYS"
    }
    try:
        response = httpx.post(url, json=payload, headers=headers, timeout=30)
        return response.json()
    except Exception as e:
        return {"error": str(e)}


def get_instance_status(instance_name: str):
    url = f"{EVO_URL}/instance/connectionState/{instance_name}"
    try:
        response = httpx.get(url, headers=headers, timeout=30)
        return response.json()
    except Exception as e:
        return {"error": str(e)}


def get_qrcode(instance_name: str):
    url = f"{EVO_URL}/instance/connect/{instance_name}"
    try:
        response = httpx.get(url, headers=headers, timeout=30)
        return response.json()
    except Exception as e:
        return {"error": str(e)}


def send_whatsapp_message(instance_name: str, number: str, text: str):
    """Envia mensagem de texto"""
    url = f"{EVO_URL}/message/sendText/{instance_name}"
    payload = {
        "number": number,
        "text": text
    }
    try:
        response = httpx.post(url, json=payload, headers=headers, timeout=30)
        return response.json()
    except Exception as e:
        return {"error": str(e)}


def send_whatsapp_media(instance_name: str, number: str, media_base64: str, media_type: str, filename: str = "arquivo", caption: str = ""):
    """Envia midia (imagem, PDF, audio, video)"""
    url = f"{EVO_URL}/message/sendMedia/{instance_name}"
    
    # Determina o mediatype
    mediatype = "document"
    if media_type.startswith("image/"):
        mediatype = "image"
    elif media_type.startswith("video/"):
        mediatype = "video"
    elif media_type.startswith("audio/"):
        mediatype = "audio"
    
    payload = {
        "number": number,
        "mediatype": mediatype,
        "mimetype": media_type,
        "caption": caption,
        "media": media_base64,
        "fileName": filename
    }
    
    try:
        response = httpx.post(url, json=payload, headers=headers, timeout=60)
        return response.json()
    except Exception as e:
        return {"error": str(e)}


def logout_instance(instance_name: str):
    url = f"{EVO_URL}/instance/logout/{instance_name}"
    try:
        response = httpx.delete(url, headers=headers, timeout=30)
        return response.json()
    except Exception as e:
        return {"error": str(e)}