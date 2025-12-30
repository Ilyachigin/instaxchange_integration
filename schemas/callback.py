from datetime import datetime
from typing import Any, Dict, Optional
from pydantic import BaseModel, ConfigDict, Field


class WebhookData(BaseModel):
    model_config = ConfigDict(extra="allow")
    amountInFiat: float
    fiatCurrency: str
    amountInCrypto: float
    cryptoCurrency: str
    status: str
    statusReason: Optional[str] = None
    walletAddress: Optional[str] = None
    additionalData: Optional[Dict[str, Any]] = None
    sessionId: Optional[str] = None
    createdAt: Optional[datetime] = None


class InvoiceData(BaseModel):
    model_config = ConfigDict(extra="allow")
    email: Optional[str] = Field(default=None, alias="Email")
    name: Optional[str] = Field(default=None, alias="Name")
    credit_card_number: Optional[str] = Field(default=None, alias="Credit_card_number")
    invoice_id: Optional[str] = Field(default=None, alias="Invoice_ID")
    status: Optional[str] = Field(default=None, alias="Status")
    wallet_address: Optional[str] = Field(default=None, alias="Wallet_address")
    details: Optional[str] = Field(default=None, alias="Details")
    invoice_date: Optional[str] = Field(default=None, alias="Invoice_date")
    deposit_tx_id: Optional[str] = Field(default=None, alias="Deposit_tx_ID")
    deposit_tx_amount: Optional[str] = Field(default=None, alias="Deposit_tx_amount")
    deposit_tx_status: Optional[str] = Field(default=None, alias="Deposit_tx_status")
    withdraw_tx_id: Optional[str] = Field(default=None, alias="Withdraw_tx_ID")
    withdraw_tx_amount: Optional[str] = Field(default=None, alias="Withdraw_tx_amount")
    withdraw_tx_status: Optional[str] = Field(default=None, alias="Withdraw_tx_status")


class GatewayCallback(BaseModel):
    model_config = ConfigDict(extra="allow")
    webhookId: str
    transactionId: str
    reference: Optional[str] = None
    data: WebhookData
    invoiceData: Optional[InvoiceData] = None
    createdAt: Optional[datetime] = None