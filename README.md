# UPI QR Code Generator

Production-ready FastAPI and Jinja2 web app for generating NPCI-compatible UPI payment QR codes.

## Setup

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000>. Swagger documentation is available at <http://127.0.0.1:8000/docs>.

## API

```http
POST /api/generate-qr
Content-Type: application/json

{
  "upi_id": "rahul@icici12",
  "payee_name": "Rahul Yadav",
  "amount": 500,
  "note": "Order #102"
}
```

The JSON response contains `upi_url` and `qr_image_base64`. The alias `POST /api/v1/qr` is also available.
