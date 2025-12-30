import json
import jwt
import hashlib
import base64
from datetime import datetime
from typing import Dict
from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes

import config
from utils.db import DatabaseStorage


db = DatabaseStorage()

METHOD_LIST = {
    "ideal": "redirect", "bancontact": "redirect", "apple_pay": "iframe",
    "google_pay": "iframe", "interac": "iframe", "pix":"iframe",
    "blik": "redirect", "mbway": "redirect", "multibanco": "iframe"
}


def gateway_body(business_data: Dict) -> Dict:
    request_body = business_data.get("payment", {})
    settings_body = business_data.get("settings", {})
    extra_return_param = request_body.get("extra_return_param").lower()

    payment_brand = (
        extra_return_param if extra_return_param in METHOD_LIST
        else business_data.get("settings", {}).get("method")
    )

    return {
        **customer_params(business_data),
        "accountRefId": settings_body.get("ref_id", ""),
        "fromAmount": f"{request_body.get('gateway_amount') / 100:.2f}",
        "fromCurrency": request_body.get("gateway_currency"),
        "toCurrency": settings_body.get("to_currency", ""),
        "address": settings_body.get("address", ""),
        "amountDirection": "sending",
        "method": payment_brand,
        "returnUrl": business_data.get("processing_url"),
        "webhookRef": request_body.get("token"),
    }


def gateway_callback_body(data: dict) -> tuple[str | None, dict[str, str | int]]:
    request_data = data.get("data")

    token = request_data.get("sessionId")
    status = status_mapping(request_data.get("status"))

    logs_response = {
        "response": "ok",
        "duration": 0.01, # dummy value for duration
        "status_code": 200
    }

    callback_body = {
        "kind": "callback",
        "url": f"{config.BASE_URL}/callback",
        "body": data,
        "status": status,
        "response": logs_response,
        "currency": request_data.get("fiatCurrency"),
        "amount": int(float(request_data.get("amountInFiat")) * 100)
    }
    callback_body["logs"] = response_logs_params(callback_body)

    if status == "declined":
        callback_body["reason"] = request_data.get("statusReason") or f"Transaction is {status}"

    return token, callback_body


def gateway_pay_response(logs_data: dict) -> Dict:
    response_body = logs_data.get("response", {}).get("response")
    token = response_body.get("id")

    processing_url = response_body.get("return_url", {})
    transaction_status = status_mapping(response_body.get("status"))

    response = {
        "status": "OK",
        "gateway_token": token,
        "result": transaction_status,
        "processing_url": processing_url,
        "redirect_request": response_redirect_params(response_body),
        "logs": response_logs_params(logs_data)
    }

    return response


def gateway_status_response(logs_data: dict):
    gateway_response = logs_data.get("response", {}).get("response", {})

    currency = gateway_response.get("fromCurrency")
    status = status_mapping(gateway_response.get("sessionStatus"))
    description = gateway_response.get("depositStatusReason", {})

    return {
        "result": "OK",
        "status": status,
        "details": description or status,
        "amount": amount_response(gateway_response),
        "currency": currency,
        "logs": response_logs_params(logs_data)
    }


def gateway_decline_response(logs_data: dict | str):
    request_body = logs_data.get("body", {})
    gateway_response = logs_data.get("response", {})

    data = gateway_response.get("body", {})
    reason = (
        json.loads(data).get("error", {})
        if isinstance(data, str) and data.lstrip().startswith("{")
        else data
    )

    result = {
        "result": "OK",
        "status": 'declined',
        "details": reason,
        "amount": amount_response(request_body),
        "logs": response_logs_params(logs_data)
    }

    return result


def customer_params(business_data: dict) -> Dict:
    request_body = business_data.get("params", {}).get("customer")

    params = {
        "firstName": request_body.get("first_name"),
        "lastName": request_body.get("last_name"),
        "email": request_body.get("email"),
        "phone": request_body.get("phone")
    }

    return {k: v for k, v in params.items() if v is not None}


def response_redirect_params(redirect_request: dict) -> Dict:
    step = redirect_request.get("next_step", {}).get("reason")
    method = redirect_request.get("method")

    redirect_method = METHOD_LIST[method]

    if redirect_method == "iframe":
        redirect_url =  f"{config.BASE_URL}/checkout"
        redirect_type = "post"
        redirect_params = {
            "url": f"{config.GATEWAY_URL}{step}"
        }
    else:
        redirect_url =  f"{config.GATEWAY_URL}{step}"
        redirect_type = "get"
        redirect_params = {}

    redirect_response = {
        "url": redirect_url,
        "params": redirect_params,
        "type": redirect_type
    }

    return redirect_response


def response_logs_params(data: dict) -> list | dict:
    response = data.get("response") or {}

    return [{
        "gateway": "Instaxchange",
        "request": {
            "url": data.get("url"),
            "params": data.get("body"),
        },
        "status": response.get("status_code"),
        "response": response.get("response"),
        "kind": data.get("kind"),
        "created_at": datetime.now().isoformat(),
        "duration": response.get("duration"),
    }]


def status_mapping(status: str) -> str:
    # "initiated" | "pending" | "processing" | "completed" | "failed",
    mapping = {
        "completed": "approved",
        "failed": "declined"
    }

    return mapping.get(status, "pending")


def callback_jwt(callback_body: dict, sign_key: str) -> str:
    return jwt.encode(
        payload=callback_body,
        key=sign_key,
        algorithm="HS512"
    )


def merchant_token_encrypt(merchant_token: str, sign_key: str) -> dict:
    def pad(data: bytes) -> bytes:
        pad_len = 16 - (len(data) % 16)
        return data + bytes([pad_len] * pad_len)

    key = sign_key.encode('utf-8')[:32]
    iv = get_random_bytes(16)

    cipher = AES.new(key, AES.MODE_CBC, iv)
    padded_data = pad(merchant_token.encode('utf-8'))
    encrypted = cipher.encrypt(padded_data)

    return {
        "encrypted_data": base64.b64encode(encrypted).decode('utf-8'),
        "iv_value": base64.b64encode(iv).decode('utf-8')
    }


def headers_param(api_key: str = None) -> dict:
    headers = {
        "Content-Type": "application/json"
    }
    if api_key:
        headers["x-api-key"] = api_key

    return headers


def response_handler(request_type, pay_data: dict):
    if pay_data["response"].get("status") == "ok":
        if request_type == "pay":
            return gateway_pay_response(pay_data)
        elif request_type == "status":
            return gateway_status_response(pay_data)
        return None
    else:
        return gateway_decline_response(pay_data)


def database_insert(data: dict, bearer_token: str, webhook_key: str) -> None:
    token = data.get("id")
    if token:
        db.insert_token(token, bearer_token, webhook_key)
        db.delete_old_tokens()


def amount_response(data: dict) -> int:
    return int(float(data.get("fromAmount")) * 100)


def callback_signature(raw: bytes, secret: str) -> str:
    body = json.loads(raw)

    sorted_body = {k: body[k] for k in sorted(body.keys())}
    payload = json.dumps(sorted_body, separators=(",", ":"), ensure_ascii=False)

    return hashlib.md5(f"{payload}:{secret}".encode("utf-8")).hexdigest()

