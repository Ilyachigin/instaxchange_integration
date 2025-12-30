from pydantic import BaseModel
from typing import Optional


class CustomerParams(BaseModel):
    email: str
    first_name: str
    last_name: str
    phone: Optional[str] = None


class InnerParams(BaseModel):
    customer: CustomerParams


class PaymentInfo(BaseModel):
    token: str
    gateway_amount: int
    gateway_currency: str
    merchant_private_key: str
    extra_return_param: Optional[str]


class SettingsInfo(BaseModel):
    method: str
    ref_id: str
    to_currency: str
    address: str
    api_key: str
    sign_key: str
    webhook_key: str


class PaymentRequest(BaseModel):
    params: Optional[InnerParams]
    payment: PaymentInfo
    settings: SettingsInfo
    processing_url: str
    method_name: Optional[str]
