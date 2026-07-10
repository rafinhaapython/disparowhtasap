# 💬 Disparo WhatsApp — App Completo

Sistema profissional de disparo de mensagens em massa no WhatsApp, com painel administrativo, controle de créditos e envio de mídia.

---

## 🎯 Funcionalidades

### 👤 Para Usuários
- ✅ Cadastro e login por email (com código OTP)
- ✅ 50 mensagens grátis ao criar conta
- ✅ Conectar próprio WhatsApp via QR Code
- ✅ Gerenciar contatos (manual ou CSV/Excel)
- ✅ Templates de mensagens salvos
- ✅ Envio individual e em massa
- ✅ Envio de texto, imagens, PDFs, vídeos e áudios
- ✅ Variáveis dinâmicas: `{nome}`, `{primeiro_nome}`, `{telefone}`
- ✅ Tela de recarga com contato direto pelo WhatsApp

### 👑 Para Admin (você)
- ✅ Ver todos os usuários cadastrados
- ✅ Adicionar/remover créditos
- ✅ Estatísticas do sistema
- ✅ Excluir usuários

---

## 🛠️ Tecnologias Utilizadas

| Tecnologia | Função |
|-----------|--------|
| **Python 3.14** | Linguagem principal |
| **FastAPI** | Framework web (API) |
| **SQLAlchemy** | ORM para banco de dados |
| **SQLite** | Banco de dados local |
| **JWT** | Autenticação segura |
| **Bcrypt** | Criptografia de senhas |
| **Docker** | Containers para Evolution API |
| **Evolution API** | Integração com WhatsApp |
| **PostgreSQL** | Banco da Evolution API (Docker) |
| **Redis** | Cache da Evolution API (Docker) |
| **Gmail SMTP** | Envio real de emails |
| **HTML/CSS/JS puro** | Frontend |

---

## 📁 Estrutura do Projeto