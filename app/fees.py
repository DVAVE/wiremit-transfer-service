from decimal import Decimal, ROUND_HALF_UP

FEE_RATE = Decimal("0.03")      # 3% of the amount
MIN_FEE = Decimal("2.00")       # minimum fee in USD
MIN_AMOUNT = Decimal("10.00")
MAX_AMOUNT = Decimal("1000.00")
CENT = Decimal("0.01")


def calculate_fee(amount) -> Decimal:
    """Return the transfer fee in USD: 3% of the amount, minimum 2.00.

    Raises ValueError if the amount is not a number or is outside 10-1000.
    """
    try:
        # str() avoids float artefacts such as 66.67 -> 66.670000000000001
        amount = Decimal(str(amount))
    except Exception:
        raise ValueError("Amount must be a number")

    if not amount.is_finite():
        raise ValueError("Amount must be a finite number")
    if amount < MIN_AMOUNT or amount > MAX_AMOUNT:
        raise ValueError("Amount must be between 10 and 1000")

    fee = (amount * FEE_RATE).quantize(CENT, rounding=ROUND_HALF_UP)
    return max(fee, MIN_FEE)