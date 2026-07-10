import smtplib
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

load_dotenv()

EMAIL_USER = os.getenv("EMAIL_USER")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")
EMAIL_FROM_NAME = os.getenv("EMAIL_FROM_NAME", "Disparo WhatsApp")


def send_otp_email(to_email: str, code: str) -> bool:
    """Envia codigo OTP por email"""
    try:
        # Configuracao do email
        msg = MIMEMultipart('alternative')
        msg['Subject'] = f"🔐 Seu código de acesso: {code}"
        msg['From'] = f"{EMAIL_FROM_NAME} <{EMAIL_USER}>"
        msg['To'] = to_email

        # HTML bonito do email
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
        </head>
        <body style="font-family: Arial, sans-serif; background: #f4f4f4; padding: 20px; margin: 0;">
            <div style="max-width: 500px; margin: 0 auto; background: white; border-radius: 10px; overflow: hidden; box-shadow: 0 4px 15px rgba(0,0,0,0.1);">
                
                <div style="background: linear-gradient(135deg, #25D366 0%, #128C7E 100%); padding: 30px; text-align: center;">
                    <h1 style="color: white; margin: 0; font-size: 28px;">💬 Disparo WhatsApp</h1>
                </div>
                
                <div style="padding: 40px 30px; text-align: center;">
                    <h2 style="color: #333; margin: 0 0 15px 0;">Seu código de verificação</h2>
                    <p style="color: #666; font-size: 14px; margin: 0 0 30px 0;">Digite este código no aplicativo para entrar:</p>
                    
                    <div style="background: #f8f9fa; padding: 25px; border-radius: 10px; border: 2px dashed #25D366; margin: 20px 0;">
                        <span style="font-size: 42px; font-weight: bold; letter-spacing: 8px; color: #128C7E;">{code}</span>
                    </div>
                    
                    <p style="color: #999; font-size: 13px; margin: 30px 0 0 0;">
                        ⏱️ Este código expira em <strong>10 minutos</strong>
                    </p>
                    <p style="color: #999; font-size: 13px; margin: 5px 0 0 0;">
                        🔒 Se você não solicitou este código, ignore este email
                    </p>
                </div>
                
                <div style="background: #f8f9fa; padding: 20px; text-align: center; border-top: 1px solid #e0e0e0;">
                    <p style="color: #999; font-size: 12px; margin: 0;">
                        © 2026 Disparo WhatsApp - Todos os direitos reservados
                    </p>
                </div>
            </div>
        </body>
        </html>
        """

        # Texto simples (fallback)
        text = f"""
        Disparo WhatsApp
        
        Seu código de verificação: {code}
        
        Este código expira em 10 minutos.
        Se você não solicitou este código, ignore este email.
        """

        msg.attach(MIMEText(text, 'plain'))
        msg.attach(MIMEText(html, 'html'))

        # Enviar via Gmail
        with smtplib.SMTP('smtp.gmail.com', 587) as server:
            server.starttls()
            server.login(EMAIL_USER, EMAIL_PASSWORD)
            server.send_message(msg)
        
        print(f"✅ Email enviado para {to_email}")
        return True

    except Exception as e:
        print(f"❌ Erro ao enviar email: {e}")
        return False