#!/usr/bin/env python3
"""
Test script cho VNPT SmartReader OCR + SmartBot API.
Chạy: cd backend && uv run python scripts/test_vnpt_api.py
"""
import json
import time
import sys
from pathlib import Path

import httpx

# Load credentials
ENV_PATH = Path(__file__).resolve().parent.parent.parent / "api_mau/VNPT/VNPT/.env"
SAMPLE_PDF = Path(__file__).resolve().parent.parent / "data_demo/tenders/pdfs/HSMT_BVPhoi_ThietBi_CNTT.pdf"

env = {}
with open(ENV_PATH) as f:
    for line in f:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" in line:
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip()

# --- SmartReader headers ---
SR_HEADERS = {
    "Authorization": env["SMARTREADER_ACCESS_TOKEN"],
    "Token-id": env["SMARTREADER_TOKEN_ID"],
    "Token-key": env["SMARTREADER_TOKEN_KEY"],
}

# --- SmartBot headers ---
SB_HEADERS = {
    "Authorization": env["SMARTBOT_ACCESS_TOKEN"],
    "Token-id": env["SMARTBOT_TOKEN_ID"],
    "Token-key": env["SMARTBOT_TOKEN_KEY"],
    "Content-Type": "application/json",
}

SMARTBOT_BOT_ID = env.get("SMARTBOT_BOT_ID", "")


def test_upload(file_path: str) -> dict:
    """Step 1: Upload file lên VNPT file-service, nhận hash."""
    print(f"\n{'='*60}")
    print(f"TEST: Upload file → {Path(file_path).name}")
    print(f"{'='*60}")

    import subprocess
    result = subprocess.run([
        "curl", "-s", "-X", "POST", "https://api.idg.vnpt.vn/file-service/v1/addFile",
        "-H", f"Authorization: {env['SMARTREADER_ACCESS_TOKEN']}",
        "-H", f"Token-id: {env['SMARTREADER_TOKEN_ID']}",
        "-H", f"Token-key: {env['SMARTREADER_TOKEN_KEY']}",
        "-H", "mac-address: EGOV-DIGDOC-WEB-API",
        "-F", f"file=@{file_path}",
        "-F", "title=BidFusion test",
        "-F", "description=Test upload",
    ], capture_output=True, text=True, timeout=30)
    resp_json = result.stdout

    class FakeResp:
        status_code = 200 if "IDG-00000000" in resp_json else 400
        def json(self):
            return json.loads(resp_json)
    resp = FakeResp()

    result = resp.json()
    print(f"  Status: {resp.status_code}")
    print(f"  Message: {result.get('message', '')}")

    obj = result.get("object", {})
    if obj:
        print(f"  ✓ Hash: {obj.get('hash', '')}")
        print(f"  ✓ FileType: {obj.get('fileType', '')}")
        print(f"  ✓ FileName: {obj.get('fileName', '')}")
    else:
        print(f"  ✗ Error: {result}")

    return obj


def test_ocr_scan(file_hash: str, file_type: str) -> dict:
    """Step 2: OCR cơ bản (scan) — đọc text từ file đã upload."""
    print(f"\n{'='*60}")
    print(f"TEST: OCR scan (cơ bản)")
    print(f"{'='*60}")

    body = {
        "file_hash": file_hash,
        "file_type": file_type,
        "token": "bidfusion_test_token",
        "client_session": "bidfusion-session-001",
        "details": True,
    }
    print(f"  Body: {json.dumps(body, indent=2)}")

    headers = {**SR_HEADERS, "mac-address": "mac-address", "Content-Type": "application/json"}
    resp = httpx.post(
        "https://api.idg.vnpt.vn/rpa-service/aidigdoc/v1/ocr/scan",
        headers=headers,
        json=body,
        timeout=120,
    )

    result = resp.json()
    print(f"  Status: {resp.status_code}")
    print(f"  Message: {result.get('message', '')}")
    errors = result.get("errors", [])
    if errors:
        print(f"  ✗ Errors: {errors}")
    obj = result.get("object", {})
    if obj:
        print(f"  ✓ Keys: {list(obj.keys())[:10]}")
        content = json.dumps(obj, ensure_ascii=False)[:1000]
        print(f"  ✓ Content preview: {content}")

    return result


def test_ocr_scan_table(file_hash: str, file_type: str) -> dict:
    """Step 2b: OCR nâng cao (scan-table) — đọc text + bảng."""
    print(f"\n{'='*60}")
    print(f"TEST: OCR scan-table (nâng cao)")
    print(f"{'='*60}")

    body = {
        "file_hash": file_hash,
        "file_type": file_type,
        "token": "bidfusion_test_token",
        "client_session": "bidfusion-session-001",
        "details": True,
    }
    print(f"  Body: {json.dumps(body, indent=2)}")

    headers = {**SR_HEADERS, "mac-address": "mac-address", "Content-Type": "application/json"}
    resp = httpx.post(
        "https://api.idg.vnpt.vn/rpa-service/aidigdoc/v1/ocr/scan-table",
        headers=headers,
        json=body,
        timeout=120,
    )

    result = resp.json()
    print(f"  Status: {resp.status_code}")
    print(f"  Message: {result.get('message', '')}")
    errors = result.get("errors", [])
    if errors:
        print(f"  ✗ Errors: {errors}")
    obj = result.get("object", {})
    if obj:
        print(f"  ✓ Keys: {list(obj.keys())[:10]}")
        content = json.dumps(obj, ensure_ascii=False)[:1000]
        print(f"  ✓ Content preview: {content}")

    return result


def test_ocr_async(file_hash: str, file_type: str) -> dict:
    """Step 2c: OCR nâng cao bất đồng bộ — submit rồi poll kết quả."""
    print(f"\n{'='*60}")
    print(f"TEST: OCR scan-table async (bất đồng bộ)")
    print(f"{'='*60}")

    body = {
        "file_hash": file_hash,
        "file_type": file_type,
        "token": "bidfusion_test_token",
        "client_session": "bidfusion-session-001",
        "details": True,
        "exporter": "json",
    }
    print(f"  Body: {json.dumps(body, indent=2)}")

    headers = {**SR_HEADERS, "mac-address": "mac-address", "Content-Type": "application/json"}
    resp = httpx.post(
        "https://api.idg.vnpt.vn/rpa-service/aidigdoc/v1/integration/ocr/scan-table",
        headers=headers,
        json=body,
        timeout=60,
    )

    result = resp.json()
    print(f"  Status: {resp.status_code}")
    print(f"  Message: {result.get('message', '')}")
    errors = result.get("errors", [])
    if errors:
        print(f"  ✗ Errors: {errors}")

    obj = result.get("object", {})
    session_id = obj.get("session_id", "")
    if session_id:
        print(f"  ✓ session_id: {session_id}")
        print(f"  Polling kết quả (tối đa 30s)...")

        for i in range(10):
            time.sleep(3)
            poll_resp = httpx.post(
                "https://api.idg.vnpt.vn/rpa-service/aidigdoc/v1/integration/ocr/scan-table/result",
                headers=headers,
                json={"session_id": session_id},
                timeout=30,
            )
            poll_data = poll_resp.json()
            poll_obj = poll_data.get("object", {})
            status = poll_obj.get("status", poll_data.get("message", ""))
            print(f"    Poll {i+1}: {status}")

            if status in ["DONE", "IDG-00000000"]:
                print(f"  ✓ OCR hoàn tất!")
                content = json.dumps(poll_data, ensure_ascii=False)[:2000]
                print(f"  Content: {content}")
                return poll_data
            elif "ERROR" in str(status).upper():
                print(f"  ✗ Lỗi: {poll_data}")
                return poll_data
    else:
        print(f"  Full response: {json.dumps(result, indent=2, ensure_ascii=False)[:1000]}")

    return result


def test_smartbot(text: str) -> dict:
    """Test SmartBot conversation API."""
    print(f"\n{'='*60}")
    print(f"TEST: SmartBot Conversation")
    print(f"{'='*60}")

    if not SMARTBOT_BOT_ID:
        print("  ✗ SMARTBOT_BOT_ID chưa được điền trong .env")
        print("  → Mở file 'Hướng dẫn khởi tạo kịch bản.pptx' để tạo bot")
        return {}

    body = {
        "bot_id": SMARTBOT_BOT_ID,
        "sender_id": "bidfusion_test",
        "text": text,
        "input_channel": "livechat",
        "session_id": f"bidfusion-{int(time.time())}",
        "metadata": {"button_variables": []},
    }
    print(f"  Bot ID: {SMARTBOT_BOT_ID}")
    print(f"  Text: {text}")

    resp = httpx.post(
        "https://assistant-stream.vnpt.vn/v1/conversation",
        headers=SB_HEADERS,
        json=body,
        timeout=30,
    )

    print(f"  Status: {resp.status_code}")
    if resp.status_code == 200:
        try:
            result = resp.json()
            print(f"  ✓ Response: {json.dumps(result, ensure_ascii=False)[:1500]}")
            return result
        except Exception:
            print(f"  ✓ Response (text): {resp.text[:1500]}")
            return {"text": resp.text}
    else:
        print(f"  ✗ Error: {resp.text[:500]}")
        return {"error": resp.text}


if __name__ == "__main__":
    print("=" * 60)
    print("  VNPT API TEST — SmartReader + SmartBot")
    print("=" * 60)
    print(f"  ENV: {ENV_PATH}")
    print(f"  PDF: {SAMPLE_PDF}")
    print(f"  SmartReader Token-id: {env.get('SMARTREADER_TOKEN_ID', 'MISSING')}")
    print(f"  SmartBot Token-id: {env.get('SMARTBOT_TOKEN_ID', 'MISSING')}")
    print(f"  SmartBot Bot-id: {SMARTBOT_BOT_ID or 'CHƯA ĐIỀN'}")

    # 1. Upload
    upload_result = test_upload(str(SAMPLE_PDF))
    if not upload_result:
        print("\n✗ Upload thất bại, dừng test.")
        sys.exit(1)

    file_hash = upload_result["hash"]
    file_type = upload_result["fileType"]

    # 2. OCR scan (cơ bản)
    test_ocr_scan(file_hash, file_type)

    # 3. OCR scan-table (nâng cao)
    test_ocr_scan_table(file_hash, file_type)

    # 4. OCR async
    test_ocr_async(file_hash, file_type)

    # 5. SmartBot
    test_smartbot("Chương trình Hackathon có gì đặc biệt?")

    print(f"\n{'='*60}")
    print("  TEST HOÀN TẤT")
    print(f"{'='*60}")
