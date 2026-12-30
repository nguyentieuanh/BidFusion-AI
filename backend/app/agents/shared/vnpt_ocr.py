"""VNPT SmartReader OCR API client."""
import json
import subprocess
import time
from pathlib import Path

from app.config import settings


def _load_vnpt_env() -> dict[str, str]:
    """Load VNPT credentials from api_mau .env file."""
    env_path = Path(__file__).resolve().parent.parent.parent.parent.parent / "api_mau/VNPT/VNPT/.env"
    if not env_path.exists():
        env_path = Path(__file__).resolve().parent.parent.parent.parent / ".env"

    env = {}
    with open(env_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip()
    return env


def _bearer(token: str) -> str:
    return token if token.startswith("Bearer ") else f"Bearer {token}"


def upload_file(file_path: str) -> dict:
    """Upload file to VNPT file-service, return {hash, fileType}."""
    env = _load_vnpt_env()
    result = subprocess.run([
        "curl", "-s", "-X", "POST", "https://api.idg.vnpt.vn/file-service/v1/addFile",
        "-H", f"Authorization: {_bearer(env['SMARTREADER_ACCESS_TOKEN'])}",
        "-H", f"Token-id: {env['SMARTREADER_TOKEN_ID']}",
        "-H", f"Token-key: {env['SMARTREADER_TOKEN_KEY']}",
        "-H", "mac-address: EGOV-DIGDOC-WEB-API",
        "-F", f"file=@{file_path}",
        "-F", "title=BidFusion OCR",
        "-F", "description=HSMT document",
    ], capture_output=True, text=True, timeout=30)
    data = json.loads(result.stdout)
    if data.get("message") != "IDG-00000000":
        raise RuntimeError(f"VNPT upload failed: {data}")
    return data["object"]


def ocr_scan(file_hash: str, file_type: str) -> dict:
    """OCR cơ bản — trả về text + bboxes per page."""
    env = _load_vnpt_env()
    body = {
        "file_hash": file_hash,
        "file_type": file_type,
        "token": "bidfusion",
        "client_session": f"bf-{int(time.time())}",
        "details": True,
    }
    result = subprocess.run([
        "curl", "-s", "-X", "POST", "https://api.idg.vnpt.vn/rpa-service/aidigdoc/v1/ocr/scan",
        "-H", f"Authorization: {_bearer(env['SMARTREADER_ACCESS_TOKEN'])}",
        "-H", f"Token-id: {env['SMARTREADER_TOKEN_ID']}",
        "-H", f"Token-key: {env['SMARTREADER_TOKEN_KEY']}",
        "-H", "mac-address: mac-address",
        "-H", "Content-Type: application/json",
        "-d", json.dumps(body),
    ], capture_output=True, text=True, timeout=120)
    data = json.loads(result.stdout)
    if data.get("message") != "IDG-00000000":
        raise RuntimeError(f"VNPT OCR scan failed: {data}")
    return data["object"]


def ocr_scan_table(file_hash: str, file_type: str) -> dict:
    """OCR nâng cao — text + bảng + font styles."""
    env = _load_vnpt_env()
    body = {
        "file_hash": file_hash,
        "file_type": file_type,
        "token": "bidfusion",
        "client_session": f"bf-{int(time.time())}",
        "details": True,
    }
    result = subprocess.run([
        "curl", "-s", "-X", "POST", "https://api.idg.vnpt.vn/rpa-service/aidigdoc/v1/ocr/scan-table",
        "-H", f"Authorization: {_bearer(env['SMARTREADER_ACCESS_TOKEN'])}",
        "-H", f"Token-id: {env['SMARTREADER_TOKEN_ID']}",
        "-H", f"Token-key: {env['SMARTREADER_TOKEN_KEY']}",
        "-H", "mac-address: mac-address",
        "-H", "Content-Type: application/json",
        "-d", json.dumps(body),
    ], capture_output=True, text=True, timeout=120)
    data = json.loads(result.stdout)
    if data.get("message") != "IDG-00000000":
        raise RuntimeError(f"VNPT OCR scan-table failed: {data}")
    return data["object"]


def ocr_async(file_hash: str, file_type: str, poll_interval: int = 3, max_polls: int = 20) -> dict:
    """OCR nâng cao bất đồng bộ — submit + poll kết quả."""
    env = _load_vnpt_env()
    headers_args = [
        "-H", f"Authorization: {_bearer(env['SMARTREADER_ACCESS_TOKEN'])}",
        "-H", f"Token-id: {env['SMARTREADER_TOKEN_ID']}",
        "-H", f"Token-key: {env['SMARTREADER_TOKEN_KEY']}",
        "-H", "mac-address: mac-address",
        "-H", "Content-Type: application/json",
    ]

    body = {
        "file_hash": file_hash,
        "file_type": file_type,
        "token": "bidfusion",
        "client_session": f"bf-{int(time.time())}",
        "details": True,
        "exporter": "json",
    }
    result = subprocess.run([
        "curl", "-s", "-X", "POST",
        "https://api.idg.vnpt.vn/rpa-service/aidigdoc/v1/integration/ocr/scan-table",
        *headers_args, "-d", json.dumps(body),
    ], capture_output=True, text=True, timeout=60)
    data = json.loads(result.stdout)
    if data.get("message") != "IDG-00000000":
        raise RuntimeError(f"VNPT OCR async submit failed: {data}")

    session_id = data["object"]["session_id"]

    for _ in range(max_polls):
        time.sleep(poll_interval)
        poll_result = subprocess.run([
            "curl", "-s", "-X", "POST",
            "https://api.idg.vnpt.vn/rpa-service/aidigdoc/v1/integration/ocr/scan-table/result",
            *headers_args, "-d", json.dumps({"session_id": session_id}),
        ], capture_output=True, text=True, timeout=30)
        poll_data = json.loads(poll_result.stdout)
        status = poll_data.get("object", {}).get("status", "")
        if status == "DONE" or poll_data.get("message") == "IDG-00000000":
            return poll_data.get("object", poll_data)
        if "ERROR" in str(status).upper():
            raise RuntimeError(f"VNPT OCR async failed: {poll_data}")

    raise TimeoutError(f"VNPT OCR async timed out after {max_polls * poll_interval}s")
