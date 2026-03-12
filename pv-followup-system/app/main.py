from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.database.mongodb import connect_to_mongo, close_mongo_connection

# Import our new router
from app.routes.reports import router as reports_router
from app.routes.auth import router as auth_router
from app.routes.followups import router as followups_router
from app.routes.signals import router as signals_router
from app.routes.analyst import router as analyst_router
from app.routes.admin import router as admin_router
from app.routes.nlp import router as nlp_router
from app.routes.safety_analyst import router as safety_analyst_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await connect_to_mongo()
    yield
    # Shutdown
    await close_mongo_connection()

app = FastAPI(
    title="VigiSense — Pharmacovigilance API",
    description="AI-powered Adverse Drug Reaction tracking and safety signal detection.",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS so React from localhost:3000 can talk to this backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Since this is dev, allow all temporarily
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register the router in our app
app.include_router(auth_router)
app.include_router(reports_router)
app.include_router(followups_router)
app.include_router(signals_router)
app.include_router(analyst_router)
app.include_router(admin_router)
app.include_router(nlp_router)
app.include_router(safety_analyst_router)

@app.get("/")
def read_root():
    return {
        "system": "VigiSense — Pharmacovigilance System",
        "version": "1.0.0",
        "status": "operational",
        "docs": "/docs"
    }
