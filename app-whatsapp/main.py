from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import asyncio
from database import engine, Base
import models
import routes_auth
import routes_contacts
import routes_admin
import routes_whatsapp
import routes_templates
import routes_schedule
from scheduler import scheduler_loop

# Cria as tabelas no banco de dados
Base.metadata.create_all(bind=engine)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Inicia o scheduler em background
    task = asyncio.create_task(scheduler_loop())
    yield
    task.cancel()


app = FastAPI(title="App Disparo WhatsApp", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")

app.include_router(routes_auth.router)
app.include_router(routes_contacts.router)
app.include_router(routes_admin.router)
app.include_router(routes_whatsapp.router)
app.include_router(routes_templates.router)
app.include_router(routes_schedule.router)


@app.get("/")
def home():
    return FileResponse("templates/index.html")


@app.get("/login")
def login_page():
    return FileResponse("templates/login.html")


@app.get("/dashboard")
def dashboard():
    return FileResponse("templates/dashboard.html")


@app.get("/admin")
def admin_page():
    return FileResponse("templates/admin.html")


@app.get("/recarga")
def recarga():
    return FileResponse("templates/recarga.html")


@app.get("/api")
def api_info():
    return {"status": "API rodando", "docs": "/docs"}