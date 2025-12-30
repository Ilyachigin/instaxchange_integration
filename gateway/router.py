from fastapi import APIRouter, Request, Form
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse

from schemas.payment import PaymentRequest
from schemas.status import GatewayStatus
from gateway.handler import (
    handle_pay,
    handle_status,
    handle_callback
)


router = APIRouter()
templates = Jinja2Templates(directory="utils")


@router.post("/pay")
async def pay(data: PaymentRequest):
    return await handle_pay(data)


@router.post("/status")
async def status(data: GatewayStatus):
    return await handle_status(data)


@router.post("/callback")
async def callback(request: Request):
    raw = await request.body()
    headers = dict(request.headers)
    return await handle_callback(raw, headers)


@router.post("/checkout", response_class=HTMLResponse)
def checkout_page(request: Request, url: str = Form(...)):
    return templates.TemplateResponse(
        "checkout.html",
        {
            "request": request,
            "session_url": url
        }
    )