from decimal import Decimal
from typing import Optional

import psycopg
from fastapi import FastAPI, HTTPException, Path
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.db import get_connection
from app.fees import calculate_fee

app = FastAPI(title="Wiremit Transfer Service")

VALID_STATUSES = {"PENDING", "PAID", "FAILED", "CANCELLED"}
BIGINT_MAX = 2**63 - 1
CENT = Decimal("0.01")


class TransferIn(BaseModel):
    customerId: int
    recipientId: int
    amount: Decimal


def to_response(row: dict) -> dict:
    """Convert a database row into the JSON shape returned by the API."""
    return {
        "id": row["id"],
        "customerId": row["customer_id"],
        "recipientId": row["recipient_id"],
        "amount": row["amount"],
        "fee": row["fee"],
        "total": row["total"],
        "status": row["status"],
        "createdAt": row["created_at"],
    }


# Return 400 (not FastAPI's default 422) with a readable message.
@app.exception_handler(RequestValidationError)
async def validation_error_handler(request, exc):
    messages = []
    for err in exc.errors():
        field = ".".join(
            str(p) for p in err["loc"] if p not in ("body", "query", "path")
        )
        messages.append(f"{field}: {err['msg']}" if field else err["msg"])
    return JSONResponse(status_code=400, content={"detail": "; ".join(messages)})


@app.exception_handler(psycopg.OperationalError)
async def database_down_handler(request, exc):
    return JSONResponse(
        status_code=503, content={"detail": "Database is unavailable"}
    )


@app.get("/health")
def health():
    try:
        with get_connection() as conn:
            conn.execute("SELECT 1")
    except Exception:
        return JSONResponse(
            status_code=503,
            content={"status": "error", "detail": "Database unreachable"},
        )
    return {"status": "ok"}


@app.post("/transfers", status_code=201)
def create_transfer(body: TransferIn):
    try:
        fee = calculate_fee(body.amount)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if body.amount != body.amount.quantize(CENT):
        raise HTTPException(
            status_code=400, detail="Amount cannot have more than 2 decimal places"
        )

    amount = body.amount.quantize(CENT)
    total = amount + fee

    with get_connection() as conn:
        customer = conn.execute(
            "SELECT id FROM customers WHERE id = %s", (body.customerId,)
        ).fetchone()
        if customer is None:
            raise HTTPException(
                status_code=400, detail=f"Customer {body.customerId} does not exist"
            )

        recipient = conn.execute(
            "SELECT id FROM recipients WHERE id = %s AND customer_id = %s",
            (body.recipientId, body.customerId),
        ).fetchone()
        if recipient is None:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Recipient {body.recipientId} does not exist "
                    f"or does not belong to customer {body.customerId}"
                ),
            )

        row = conn.execute(
            """
            INSERT INTO transfers
                (customer_id, recipient_id, amount, fee, total, status)
            VALUES (%s, %s, %s, %s, %s, 'PENDING')
            RETURNING *
            """,
            (body.customerId, body.recipientId, amount, fee, total),
        ).fetchone()

    return to_response(row)


@app.get("/transfers/{transfer_id}")
def get_transfer(transfer_id: int = Path(ge=1, le=BIGINT_MAX)):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM transfers WHERE id = %s", (transfer_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Transfer not found")
    return to_response(row)


@app.patch("/transfers/{transfer_id}/cancel")
def cancel_transfer(transfer_id: int = Path(ge=1, le=BIGINT_MAX)):
    with get_connection() as conn:
        # One atomic statement: only cancels if still PENDING.
        row = conn.execute(
            """
            UPDATE transfers SET status = 'CANCELLED'
            WHERE id = %s AND status = 'PENDING'
            RETURNING *
            """,
            (transfer_id,),
        ).fetchone()
        if row is not None:
            return to_response(row)

        existing = conn.execute(
            "SELECT status FROM transfers WHERE id = %s", (transfer_id,)
        ).fetchone()

    if existing is None:
        raise HTTPException(status_code=404, detail="Transfer not found")
    raise HTTPException(
        status_code=409,
        detail=f"Only PENDING transfers can be cancelled (current status: {existing['status']})",
    )


@app.get("/customers/{customer_id}/transfers")
def list_customer_transfers(
    customer_id: int = Path(ge=1, le=BIGINT_MAX),
    status: Optional[str] = None,
):
    if status is not None:
        status = status.upper()
        if status not in VALID_STATUSES:
            raise HTTPException(
                status_code=400,
                detail="status must be one of PENDING, PAID, FAILED, CANCELLED",
            )

    with get_connection() as conn:
        customer = conn.execute(
            "SELECT id FROM customers WHERE id = %s", (customer_id,)
        ).fetchone()
        if customer is None:
            raise HTTPException(status_code=404, detail="Customer not found")

        if status:
            rows = conn.execute(
                """
                SELECT * FROM transfers
                WHERE customer_id = %s AND status = %s
                ORDER BY created_at DESC, id DESC
                """,
                (customer_id, status),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT * FROM transfers
                WHERE customer_id = %s
                ORDER BY created_at DESC, id DESC
                """,
                (customer_id,),
            ).fetchall()

    return [to_response(r) for r in rows]