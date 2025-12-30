import json
from fastapi import Response

import config
from client.http import send_request
from schemas.payment import PaymentRequest
from schemas.callback import GatewayCallback
from schemas.status import GatewayStatus
from utils.logger import logger
from gateway.builder import (
    gateway_body,
    gateway_callback_body,
    headers_param,
    database_insert,
    response_handler,
    merchant_token_encrypt,
    callback_jwt,
    callback_signature,
    db
)


async def handle_pay(data: PaymentRequest):
    raw_data = data.model_dump(exclude_none=True)
    logger.info(f"Business request body: {raw_data}")
    settings = raw_data.get("settings", {})

    bearer_token = raw_data.get("payment", {}).get("merchant_private_key")
    webhook_key = settings.get("webhook_key")
    api_key = settings.get("api_key")

    gateway_payload = gateway_body(raw_data)
    url = f"{config.GATEWAY_URL}/api/session"
    headers = headers_param(api_key)

    response = send_request('POST', url, headers, gateway_payload)
    gateway_response = response.get('response')
    if isinstance(gateway_response, dict) and "id" in gateway_response:
        database_insert(response.get('response'), bearer_token, webhook_key)

    pay_data = {
        "kind": "pay",
        "url": url,
        "body": gateway_payload,
        "response": response
    }
    return response_handler("pay", pay_data)


async def handle_status(data: GatewayStatus):
    raw_data = data.model_dump(exclude_none=True)
    logger.info(f"Business request body: {raw_data}")
    settings = raw_data.get("settings", {})

    gateway_token = raw_data.get("payment", {}).get("gateway_token")
    url = f"{config.GATEWAY_URL}/api/session/{gateway_token}/status"
    headers = headers_param(settings.get("api_key"))

    response = send_request('GET', url, headers)

    status_data = {
        "kind": "status",
        "url": url,
        "body": {gateway_token},
        "response": response
    }
    return response_handler('status', status_data)


async def handle_callback(callback_data, headers):
    body = json.loads(callback_data)
    data = GatewayCallback.model_validate(body)
    raw_data = data.model_dump(exclude_none=True)

    logger.info(f"Gateway callback body: {raw_data}")
    request_data = raw_data.get("data")
    gateway_token, callback_body = gateway_callback_body(raw_data)

    header_key = headers.get("x-instaxwh-key")
    bearer_token, webhook_key = db.get_token(request_data.get("sessionId"))

    signature = callback_signature(callback_data, webhook_key)
    if bearer_token and header_key == signature:
        secure_data = merchant_token_encrypt(bearer_token, config.SIGN_KEY)
        callback_body = json.loads(json.dumps(callback_body, default=str))

        jwt_payload = {
            **callback_body,
            "secure": secure_data
        }

        jwt_token = callback_jwt(jwt_payload, config.SIGN_KEY)
        callback_headers = {
            "Authorization": f"Bearer {jwt_token}",
            "Content-Type": "application/json"
        }

        url = f"{config.BUSINESS_URL}/callbacks/v2/gateway_callbacks/{gateway_token}"
        send_request('POST', url, callback_headers, callback_body)
        return Response(content="ok", status_code=200)
    else:
        return Response(content="ok", status_code=404)

