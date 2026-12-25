from base64 import b64encode
from io import BytesIO
from urllib.parse import quote

import qrcode
from pydantic import BaseModel, field_validator


class UPIRequest(BaseModel):
    upi_id: str
    payee_name: str | None = None
    amount: float | None = None
    note: str | None = None

    @field_validator("upi_id")
    @classmethod
    def validate_upi_id(cls, value: str) -> str:
        cleaned = value.strip()
        if " " in cleaned or "\t" in cleaned or "\n" in cleaned:
            raise ValueError("UPI ID must not contain spaces")
        if not cleaned:
            raise ValueError("UPI ID is required")
        if "@" not in cleaned:
            raise ValueError("UPI ID must contain '@', for example rahul@icici12")
        if cleaned.count("@") != 1:
            raise ValueError("UPI ID must contain exactly one '@'")
        local, handle = cleaned.split("@", 1)
        if not local or not handle:
            raise ValueError("Enter a valid UPI ID")
        return cleaned

    @field_validator("payee_name")
    @classmethod
    def validate_payee_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = " ".join(value.split())
        if not cleaned:
            return None
        if len(cleaned) > 100:
            raise ValueError("Payee name must be 100 characters or fewer")
        return cleaned

    @field_validator("amount")
    @classmethod
    def validate_amount(cls, value: float | None) -> float | None:
        if value is None:
            return None
        if value <= 0:
            raise ValueError("Amount must be greater than 0")
        if value > 100000:
            raise ValueError("Amount cannot exceed ₹1,00,000")
        return round(value, 2)

    @field_validator("note")
    @classmethod
    def validate_note(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = " ".join(value.split())
        if len(cleaned) > 100:
            raise ValueError("Note must be 100 characters or fewer")
        return cleaned or None


def build_upi_url(request: UPIRequest) -> str:
    parameters = [f"pa={request.upi_id}"]
    if request.payee_name:
        parameters.append(f"pn={quote(request.payee_name, safe='')}")
    if request.amount is not None:
        parameters.append(f"am={request.amount:.2f}")
    parameters.append("cu=INR")
    if request.note:
        parameters.append(f"tn={quote(request.note, safe='')}")
    return "upi://pay?" + "&".join(parameters)


def generate_qr_png(upi_url: str) -> bytes:
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=12,
        border=4,
    )
    qr.add_data(upi_url)
    qr.make(fit=True)
    image = qr.make_image(fill_color="#0f172a", back_color="white").convert("RGB")

    buffer = BytesIO()
    image.save(buffer, format="PNG", optimize=True)
    return buffer.getvalue()


def generate_qr_base64(upi_url: str) -> str:
    return b64encode(generate_qr_png(upi_url)).decode("ascii")
