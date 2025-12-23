import os
import base64
import json
import re
import time
import httpx
import fitz  # PyMuPDF

MODEL_NAME = "azure/genailab-maas-gpt-4o"   # vision-capable model
API_KEY = "sk-FNkll2S7e5JRdhqwT_VjSg"                   # replace with your API key
ENDPOINT = "https://genailab.tcs.in" # replace with your endpoint
CHAT_COMPLETIONS_PATH = "/chat/completions"

client = httpx.Client(verify=False, timeout=60)

# ===== Hardcoded single ID file path =====
ID_FILE_PATH = "sample_aadhar.jpg"   # can be .jpg/.png/.pdf

# ===== Utilities =====
def to_data_uri(path: str) -> str:
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("utf-8")
    ext = path.lower().split(".")[-1]
    if ext in ("jpg", "jpeg"):
        mime = "image/jpeg"
    elif ext == "png":
        mime = "image/png"
    else:
        raise ValueError("Unsupported file type for direct URI")
    return f"data:{mime};base64,{b64}"

def pdf_to_images(pdf_path: str) -> list:
    """Convert PDF pages to PNG data URIs using PyMuPDF (no Poppler)."""
    doc = fitz.open(pdf_path)
    uris = []
    for page in doc:
        pix = page.get_pixmap()
        b64 = base64.b64encode(pix.tobytes("png")).decode("utf-8")
        uris.append(f"data:image/png;base64,{b64}")
    return uris

def call_vision_chat(messages: list) -> dict:
    url = ENDPOINT.rstrip("/") + CHAT_COMPLETIONS_PATH
    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    payload = {
        "model": MODEL_NAME,
        "temperature": 0.0,
        "messages": messages,
        "response_format": {"type": "json_object"}
    }
    resp = client.post(url, headers=headers, data=json.dumps(payload))
    resp.raise_for_status()
    data = resp.json()
    content = data["choices"][0]["message"].get("content", "")
    if content.strip().startswith("```"):
        content = re.sub(r"^```[a-zA-Z]*\n?", "", content.strip())
        content = re.sub(r"\n?```$", "", content.strip())
    return json.loads(content)

def build_extraction_messages(image_uris: list) -> list:
    system = {
        "role": "system",
        "content": [{"type": "text", "text": "You are a precise KYC OCR assistant. Extract fields from the ID image(s). Return strict JSON."}]
    }
    user_blocks = [
        {"type": "text", "text": (
            "Extract:\n"
            "- document_type\n- issuing_country\n- full_name\n- given_names\n- surname\n"
            "- date_of_birth (YYYY-MM-DD)\n- gender\n- id_number\n- address\n"
            "- expiry_date (YYYY-MM-DD)\n- mrz_raw\n- photo_face_present (true/false)\n- remarks"
        )}
    ]
    user_blocks += [{"type": "image_url", "image_url": {"url": uri}} for uri in image_uris]
    return [system, {"role": "user", "content": user_blocks}]

def build_blur_messages(image_uris: list) -> list:
    system = {
        "role": "system",
        "content": [{"type": "text", "text": "You are an image quality checker. Assess if the ID image(s) are blurry or clear."}]
    }
    user_blocks = [
        {"type": "text", "text": (
            "Return JSON with:\n"
            "- blur_detected (true/false)\n"
            "- blur_confidence (0-1)\n"
            "- reasons (array)"
        )}
    ]
    user_blocks += [{"type": "image_url", "image_url": {"url": uri}} for uri in image_uris]
    return [system, {"role": "user", "content": user_blocks}]

# ===== Validation helpers =====
def parse_mrz(mrz_text: str) -> dict:
    result = {"mrz_present": False, "format_valid": False, "fields": {}}
    if not mrz_text:
        return result
    mrz = re.sub(r"[ \t]", "", mrz_text.strip())
    lines = [l.strip() for l in mrz.split("\n") if l.strip()]
    if len(lines) >= 2 and all(len(l) >= 40 for l in lines[:2]):
        result["mrz_present"] = True
        l1, l2 = lines[0], lines[1]
        m_country = re.search(r"^[A-Z<]{2,3}", l1)
        m_dob = re.search(r"\d{6}", l2)
        result["format_valid"] = bool(m_country and m_dob)
        result["fields"] = {
            "country_guess": m_country.group(0).replace("<", "") if m_country else None,
            "dob_guess": m_dob.group(0) if m_dob else None
        }
    return result

def basic_field_checks(extracted: dict) -> dict:
    issues = []
    if not extracted.get("full_name"):
        issues.append("Missing full_name.")
    doc_type = (extracted.get("document_type") or "").lower()
    idnum = (extracted.get("id_number") or "").replace(" ", "")
    if doc_type == "pan" and idnum and not re.match(r"^[A-Z]{5}\d{4}[A-Z]$", idnum):
        issues.append("PAN format invalid.")
    if doc_type == "aadhaar" and idnum and not re.match(r"^\d{12}$", idnum):
        issues.append("Aadhaar format invalid.")
    for key in ["date_of_birth", "expiry_date"]:
        val = extracted.get(key)
        if val and not re.match(r"^\d{4}-\d{2}-\d{2}$", val):
            issues.append(f"{key} not in YYYY-MM-DD.")
    mrz_info = parse_mrz(extracted.get("mrz_raw") or "")
    if extracted.get("mrz_raw") and not mrz_info["format_valid"]:
        issues.append("MRZ format check failed.")
    return {"issues": issues, "mrz": mrz_info}

# ===== Main flow =====
def run_doc_kyc(image_path):
    # Handle file type
    if image_path.lower().endswith(".pdf"):
        image_uris = pdf_to_images(image_path)
    else:
        image_uris = [to_data_uri(image_path)]

    # 1. Extract fields
    extracted = call_vision_chat(build_extraction_messages(image_uris))

    # 2. Validate fields
    validations = basic_field_checks(extracted)

    # 3. Blur detection
    blur_result = call_vision_chat(build_blur_messages(image_uris))

    # 4. Metrics
    completeness_score = sum(1 for k in ["document_type","full_name","date_of_birth","id_number"] if extracted.get(k)) / 4
    format_score = 1.0 if not validations["issues"] else max(0.0, 1 - len(validations["issues"])/5)
    mrz_score = 1.0 if validations["mrz"]["format_valid"] else 0.0
    blur_score = 1.0 - blur_result.get("blur_confidence", 0.0)

    passed = not validations["issues"] and not blur_result.get("blur_detected", False)

    return {
        "model": MODEL_NAME,
        "timestamp": int(time.time()),
        "extracted": extracted,
        "validations": validations,
        "blur_validation": blur_result,
        "metrics": {
            "completeness_score": completeness_score,
            "format_score": format_score,
            "mrz_score": mrz_score,
            "blur_score": blur_score
        },
        "kyc_passed": bool(passed),
        "reasons": validations["issues"] + (blur_result.get("reasons") or [])
    }

if __name__ == "__main__":
    try:
        result = run_doc_kyc("C:\\team1_ai\\AI_Banking_KYC_Prod-Feature_Lokesh\\testing_doc\\Driving License_1.pdf")
        print(json.dumps(result, indent=2))
    except Exception as e:
        print(f"Error during KYC verification: {e}")
