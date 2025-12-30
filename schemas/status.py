from pydantic import BaseModel
from typing import Dict, Any, Union


class StatusParams(BaseModel):
    gateway_token: str


class SettingsInfo(BaseModel):
    method: str
    ref_id: str
    to_currency: str
    address: str
    api_key: str
    sign_key: str


class GatewayStatus(BaseModel):
    settings: SettingsInfo
    refund: Union[Dict[str, Any], None] = None
    payment: StatusParams
