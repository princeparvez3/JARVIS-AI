
from pathlib import Path
import secrets
import tempfile
from threading import Event, Lock
from typing import Any
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool
import uvicorn

from ui.dashboard_controller import DashboardController
from voice.speech_to_text import SpeechToText


WEB_DIR = Path(__file__).resolve().parent
STATIC_DIR = WEB_DIR

# Trusted JARVIS Chrome Extension
EXTENSION_ID = "ggfkhodffafpflfhchjhocldlnlboomh"
EXTENSION_ORIGIN = f"chrome-extension://{EXTENSION_ID}"
EXPECTED_HOST = "127.0.0.1:8000"

PERMISSION_TIMEOUT = 120

permission_lock = Lock()
chat_lock = Lock()
voice_lock = Lock()
extension_pair_lock = Lock()

voice_engine: SpeechToText | None = None
paired_extension_token: str | None = None

pending_permissions: dict[str, dict[str, Any]] = {}


def request_browser_permission(prompt: str) -> bool:
    """Request explicit approval through the browser interface."""

    request_id = uuid4().hex
    approval_event = Event()

    permission_request = {
        "request_id": request_id,
        "prompt": prompt,
        "approved": False,
        "answered": False,
        "event": approval_event,
    }

    with permission_lock:
        pending_permissions[request_id] = permission_request

    try:
        approved_in_time = approval_event.wait(
            timeout=PERMISSION_TIMEOUT
        )

        if not approved_in_time:
            return False

        with permission_lock:
            return permission_request["approved"] is True

    finally:
        with permission_lock:
            pending_permissions.pop(request_id, None)


controller = DashboardController(
    permission_callback=request_browser_permission
)


app = FastAPI(
    title="JARVIS AI",
    description="Local browser interface for JARVIS AI",
    version="1.0.0",
)

# Allow requests only from the trusted Chrome Extension origin.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[EXTENSION_ORIGIN],
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)


app.mount(
    "/static",
    StaticFiles(directory=str(STATIC_DIR)),
    name="static",
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=10000)
    selected_agent: str = Field(default="auto", max_length=50)


class PermissionDecision(BaseModel):
    approved: bool


class ExtensionPairRequest(BaseModel):
    token: str = Field(
        min_length=64,
        max_length=64,
        pattern=r"^[a-fA-F0-9]{64}$",
    )


def validate_extension_origin(
    request: Request,
    allow_missing_origin: bool = False,
) -> None:
    """Validate extension origin and local backend host."""

    origin = request.headers.get("origin", "")
    host = request.headers.get("host", "")

    if (
        origin != EXTENSION_ORIGIN
        and not (allow_missing_origin and not origin)
    ):
        raise HTTPException(
            status_code=403,
            detail="Untrusted browser extension origin.",
        )

    if host != EXPECTED_HOST:
        raise HTTPException(
            status_code=403,
            detail="Invalid local backend host.",
        )


def validate_extension_token(request: Request) -> None:
    """Validate the paired extension's bearer token."""

    # Some extension GET requests do not include an Origin header.
    # Missing Origin is allowed here only; the bearer token is still required.
    validate_extension_origin(
        request,
        allow_missing_origin=True,
    )

    authorization = request.headers.get("authorization", "")
    scheme, separator, supplied_token = authorization.partition(" ")

    if (
        not separator
        or scheme.lower() != "bearer"
        or not supplied_token
    ):
        raise HTTPException(
            status_code=401,
            detail="Extension authentication required.",
        )

    with extension_pair_lock:
        stored_token = paired_extension_token

    if (
        stored_token is None
        or not secrets.compare_digest(
            supplied_token,
            stored_token,
        )
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired extension pairing.",
        )


@app.get("/")
async def home():
    index_file = WEB_DIR / "index.html"

    if not index_file.is_file():
        raise HTTPException(
            status_code=500,
            detail="JARVIS web interface file was not found.",
        )

    return FileResponse(index_file)


@app.get("/api/status")
async def get_status() -> dict[str, Any]:
    try:
        return controller.get_status()

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Could not read JARVIS status: {exc}",
        ) from exc


@app.post("/api/extension/pair")
async def pair_extension(
    request: Request,
    pairing: ExtensionPairRequest,
) -> dict[str, Any]:
    """Pair the trusted Chrome Extension with this backend."""

    global paired_extension_token

    # Pairing always requires the exact trusted extension origin.
    validate_extension_origin(request)

    with extension_pair_lock:
        paired_extension_token = pairing.token

    return {
        "success": True,
        "message": "JARVIS Chrome Extension paired successfully.",
    }


@app.get("/api/extension/status")
async def get_extension_status(
    request: Request,
) -> dict[str, Any]:
    """Check whether the extension has a valid pairing."""

    validate_extension_token(request)

    return {
        "success": True,
        "paired": True,
        "message": "JARVIS Extension authentication successful.",
    }


@app.get("/api/permissions/pending")
async def get_pending_permission():
    """Return the next permission request awaiting a decision."""

    with permission_lock:
        for permission_request in pending_permissions.values():
            if not permission_request["answered"]:
                return {
                    "request_id": permission_request["request_id"],
                    "prompt": permission_request["prompt"],
                }

    return None


@app.post("/api/permissions/{request_id}/decision")
async def submit_permission_decision(
    request_id: str,
    decision: PermissionDecision,
):
    """Accept an explicit Allow or Deny decision from the browser."""

    with permission_lock:
        permission_request = pending_permissions.get(request_id)

        if permission_request is None:
            raise HTTPException(
                status_code=404,
                detail="Permission request not found or expired.",
            )

        if permission_request["answered"]:
            raise HTTPException(
                status_code=409,
                detail="This permission request has already been answered.",
            )

        permission_request["approved"] = decision.approved
        permission_request["answered"] = True
        permission_request["event"].set()

    return {
        "success": True,
        "approved": decision.approved,
        "message": (
            "Permission approved."
            if decision.approved
            else "Permission denied."
        ),
    }


def transcribe_browser_audio(audio_path: str) -> str:
    """Transcribe browser-recorded audio using one reusable Whisper model."""

    global voice_engine

    with voice_lock:
        if voice_engine is None:
            voice_engine = SpeechToText(model_size="small")

        return voice_engine.transcribe_audio_file(audio_path)


def process_chat_message(
    message: str,
    selected_agent: str,
) -> dict[str, Any]:
    """Run one chat request without blocking the web event loop."""

    with chat_lock:
        result = controller.process_message(
            message=message,
            selected_agent=selected_agent,
        )

    if not isinstance(result, dict):
        raise TypeError("JARVIS returned an invalid response.")

    return result


@app.post("/api/voice/transcribe")
async def transcribe_voice(request: Request) -> dict[str, Any]:
    """Receive browser audio and transcribe it using local Whisper."""

    content_type = request.headers.get("content-type", "")

    if not content_type.startswith("audio/"):
        raise HTTPException(
            status_code=415,
            detail="Unsupported audio format.",
        )

    audio_data = await request.body()

    if not audio_data:
        raise HTTPException(
            status_code=400,
            detail="No audio data received.",
        )

    if len(audio_data) > 15 * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail="Audio file is too large. Maximum size is 15 MB.",
        )

    audio_path = None

    try:
        with tempfile.NamedTemporaryFile(
            suffix=".webm",
            delete=False,
        ) as audio_file:
            audio_file.write(audio_data)
            audio_path = Path(audio_file.name)

        text = await run_in_threadpool(
            transcribe_browser_audio,
            str(audio_path),
        )

        if not text:
            raise HTTPException(
                status_code=422,
                detail="No speech could be recognized.",
            )

        return {
            "success": True,
            "text": text,
        }

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=(
                f"Voice transcription failed: "
                f"{type(exc).__name__}: {exc}"
            ),
        ) from exc

    finally:
        if audio_path is not None:
            audio_path.unlink(missing_ok=True)


@app.post("/api/chat")
async def chat(request: ChatRequest) -> dict[str, Any]:
    message = request.message.strip()

    if not message:
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty.",
        )

    try:
        return await run_in_threadpool(
            process_chat_message,
            message,
            request.selected_agent,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=(
                f"JARVIS processing failed: "
                f"{type(exc).__name__}: {exc}"
            ),
        ) from exc


if __name__ == "__main__":
    uvicorn.run(
        "ui.web.server:app",
        host="127.0.0.1",
        port=8000,
        reload=False,
    )
