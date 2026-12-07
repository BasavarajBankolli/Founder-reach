import logging
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import auth, emails, matching, outreach, profile, startups
from app.core.config import get_settings
from app.services.email_service import smtp_configured
from app.services.llm_service import active_provider, ollama_available

app = FastAPI(title="FounderReach API")
log = logging.getLogger("founderreach")


@app.middleware("http")
async def catch_unhandled(request: Request, call_next):
    """Added BEFORE the CORS middleware so CORS wraps it: a crash returns a JSON 500 that still carries
    CORS headers. Without this the browser hides the error as a network failure.
    Only the exception type and path are logged, never request data (resume text, profile contents)."""
    try:
        return await call_next(request)
    except Exception as e:  # noqa: BLE001
        log.error("unhandled %s on %s %s", type(e).__name__, request.method, request.url.path)
        return JSONResponse({"detail": "Internal server error. Check the backend logs."}, status_code=500)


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
