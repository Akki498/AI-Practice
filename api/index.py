"""
Vercel serverless entry — full FastAPI app mounted here.
Vercel detects `app` as the ASGI handler.
"""
import sys, os
# Make repo root importable so `lib.*` works
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

load_dotenv()

from api.lib.routers import jira, testcases

app = FastAPI(title="Jira Test Case Generator", version="1.0.0")

origins = os.getenv("FRONTEND_ORIGIN", "*").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(jira.router,       prefix="/api/jira")
app.include_router(testcases.router,  prefix="/api/testcases")

@app.get("/api/health")
def health():
    return {"status": "ok"}
