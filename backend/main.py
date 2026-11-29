from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from routes.admin import router as admin_router
from routes.assistant import router as assistant_router
from routes.documents import router as documents_router

app = FastAPI(title="University Voice Assistant")
app.add_middleware(
    CORSMiddleware,
     allow_origins=[
            "http://localhost:5173",           # local dev
            "https://1-group-usfh.vercel.app", # ← ADD THIS
            "https://1-group-usfh-ien24clx6-univoice.vercel.app", # ← AND THIS
        ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(admin_router, prefix="/admin", tags=["admin"])
app.include_router(documents_router, prefix="/admin", tags=["documents"])
app.include_router(assistant_router, prefix="/assistant", tags=["assistant"])


@app.get("/")
@app.get("/health")
def health():
    return {"ok": True}

