from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="CRM - Invoice Service (Démonstration K8s)", version="1.0.0")


class InvoicePreview(BaseModel):
    invoice_number: str
    customer_id: int
    amount_eur: float
    status: str = "EMISE"


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "healthy", "service": "invoice-service"}


@app.get("/api/invoices")
def list_invoices() -> list[InvoicePreview]:
    return [
        InvoicePreview(invoice_number="FAC-2026-001", customer_id=1, amount_eur=24000.0, status="PAYEE"),
        InvoicePreview(invoice_number="FAC-2026-002", customer_id=2, amount_eur=15000.0, status="EMISE"),
    ]
