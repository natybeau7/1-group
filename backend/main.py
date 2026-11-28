from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routes.assistant import router as assistant_router
from routes.documents import router as documents_router


app = FastAPI(title="UniVoice Campus")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(documents_router, prefix="/api/documents", tags=["documents"])
app.include_router(assistant_router, prefix="/api/assistant", tags=["assistant"])


@app.get("/api/health")
def health():
    return {"status": "ok"}
