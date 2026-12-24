from pathlib import Path

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError

from app.upi_service import (
    UPIRequest,
    build_upi_url,
    generate_qr_base64,
    generate_qr_png,
)


BASE_DIR = Path(__file__).resolve().parent.parent

app = FastAPI(
    title="UPI QR Code Generator",
    description="Generate NPCI-compatible UPI payment QR codes.",
    version="1.0.0",
)
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "app" / "templates")


def parse_request(
    upi_id: str,
    amount: str | None = None,
) -> UPIRequest:
    parsed_amount: float | None = None
    if amount is not None and amount.strip():
        try:
            parsed_amount = float(amount)
        except ValueError:
            raise HTTPException(status_code=422, detail="Amount must be a valid number")

    try:
        return UPIRequest(
            upi_id=upi_id,
            amount=parsed_amount,
        )
    except ValidationError as exc:
        message = "; ".join(error["msg"].replace("Value error, ", "") for error in exc.errors())
        raise HTTPException(status_code=422, detail=message)


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")


@app.post("/generate", response_class=HTMLResponse)
async def generate_form(
    request: Request,
    upi_id: str = Form(...),
    amount: str = Form(""),
):
    try:
        qr_request = parse_request(upi_id, amount)
    except HTTPException as exc:
        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={
                "error": exc.detail,
                "upi_id": upi_id,
                "amount": amount,
            },
            status_code=exc.status_code,
        )

    upi_url = build_upi_url(qr_request)
    qr_base64 = generate_qr_base64(upi_url)
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "upi_request": qr_request,
            "upi_url": upi_url,
            "qr_base64": qr_base64,
            "upi_id": upi_id,
            "amount": amount,
        },
    )


@app.post("/api/generate-qr")
async def generate_qr_api(qr_request: UPIRequest):
    upi_url = build_upi_url(qr_request)
    return {
        "upi_url": upi_url,
        "qr_image_base64": generate_qr_base64(upi_url),
    }


@app.post("/api/v1/qr")
async def generate_qr_api_v1(qr_request: UPIRequest):
    upi_url = build_upi_url(qr_request)
    return {
        "upi_url": upi_url,
        "qr_image_base64": generate_qr_base64(upi_url),
    }


@app.get("/download")
async def download_qr(
    upi_id: str,
    amount: str = "",
):
    qr_request = parse_request(upi_id, amount)
    upi_url = build_upi_url(qr_request)
    png = generate_qr_png(upi_url)
    return StreamingResponse(
        iter([png]),
        media_type="image/png",
        headers={"Content-Disposition": 'attachment; filename="upi-payment-qr.png"'},
    )
