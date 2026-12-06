from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import auth, emails, matching, outreach, profile, startups
from app.core.config import get_settings
from app.services.email_service import smtp_configured
from app.services.llm_service import active_provider, ollama_available

app = FastAPI(title="FounderReach API")
app.add_middleware(CORSMiddleware, allow_origins=[get_settings().frontend_origin],
                   allow_credentials=True, allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
                   allow_headers=["Content-Type"])
app.include_router(auth.router)
app.include_router(profile.router)
app.include_router(startups.router)
app.include_router(matching.router)
app.include_router(emails.router)
app.include_router(outreach.router)


@app.get("/health")
def health():
    p = active_provider()
    return {"status": "ok", "llm_provider": p, "ollama_ready": ollama_available() if p == "ollama" else None,
            "smtp_configured": smtp_configured()}
