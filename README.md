# Wiremit Transfer Service

This is my take-home for the Graduate Trainee (Engineering) role. It's a small transfers service: customers send USD to recipients they've saved, and Wiremit charges 3% of the amount (minimum USD 2.00). The customer pays the amount plus the fee, and amounts must be between USD 10 and 1,000.

It's built with Python (FastAPI) and PostgreSQL.

## Where I focused

I put most of my effort into the backend and the data side: a schema that enforces the rules itself, queries that I checked against the sample data by hand, and an API with validation and tests. I'm strongest here, and I'd rather hand in something I can explain line by line than a bigger project I can't.

## Project layout

```
app/        API code (main.py), database connection (db.py), fee logic (fees.py)
database/   schema.sql, seed.sql, queries.sql, verify.sql
tests/      test_fees.py (fee unit tests), test_api.py (API tests)
```

## Running it locally

You need Python 3 and PostgreSQL.

1. Create a database called `wiremit_db`.
2. Run `database/schema.sql` and then `database/seed.sql` against it (pgAdmin's Query Tool works fine).
3. Set up Python:
   ```
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
   (On Mac/Linux, activate with `source .venv/bin/activate`.)
4. Copy `.env.example` to `.env` and fill in your own database settings. `.env` is git-ignored so real passwords never get committed.
5. Start the API:
   ```
   uvicorn app.main:app --reload
   ```
6. Open http://127.0.0.1:8000/docs to try the endpoints in the browser.

## Running the tests

With the database loaded and `.env` filled in:

```
python -m pytest -v
```

There are 36 tests: 16 for the fee calculation and 20 for the API. The API tests talk to the real database, so they need the sample data loaded. Each run adds a few transfers, and re-running `seed.sql` resets everything.

## Docker and CI

I wrote a `Dockerfile`, a `docker-compose.yml` (API plus PostgreSQL, loading the schema and sample data on first start) and a GitHub Actions workflow that runs the tests on every push.

**I haven't been able to test the Docker setup**, because I don't have Docker installed on my machine. I wrote it carefully, but please treat it as untested. The GitHub Actions workflow does run on GitHub, so the Actions tab shows whether the tests pass there. To try the Docker setup: copy `.env.example` to `.env`, then run `docker compose up --build` and open http://localhost:8000/health.

## The API

| Endpoint | What it does |
|---|---|
| `GET /health` | Returns `{"status": "ok"}`, or a 503 if the database can't be reached |
| `POST /transfers` | Validates the customer, recipient and amount, works out the fee and total, saves a PENDING transfer and returns it with 201. Bad input gets a 400 with a clear message |
| `GET /transfers/{id}` | Returns one transfer, or 404 |
| `PATCH /transfers/{id}/cancel` | Cancels a PENDING transfer. 409 if it isn't PENDING, 404 if it doesn't exist |
| `GET /customers/{id}/transfers` | Lists a customer's transfers, newest first, with an optional `?status=` filter |

## Decisions and assumptions

- **The database enforces the rules too.** Amount range, `total = amount + fee` and the four allowed statuses are CHECK constraints, so bad data is rejected even if someone goes around the API.
- **Recipients can't be borrowed.** Transfers use a composite foreign key `(recipient_id, customer_id)`, so a customer can't send money to another customer's saved recipient. This is the decision I'm proudest of.
- **Money is never a float.** The database uses `NUMERIC(12,2)` and the code uses Python's `Decimal`.
- **Fee fixes.** The original function used 0.3 instead of 0.03, wrote `fee == 2` instead of assigning it, and rounded to whole dollars. I rewrote it with `Decimal`, round half up to the cent, and a USD 2.00 minimum.
- **Amounts** can have at most 2 decimal places.
- **Invalid input returns 400**, as the brief asks, rather than FastAPI's default 422.
- **Cancelling is a single SQL update** that only changes PENDING rows, so two requests at once can't both cancel the same transfer.
- **Query (b)** (totals per customer this month) counts only PENDING and PAID transfers, since no money moved for FAILED or CANCELLED ones. That was my assumption, and it's easy to change.
- **Sample data uses `NOW()`** for dates, so results of query (a) shift as time passes. Re-run `seed.sql` for a fresh set.

## What I'd do next

- Test the Docker setup properly and fix whatever it turns up.
- Give the tests their own database or wrap each test in a rolled-back transaction, so they don't depend on or change the seeded data.
- Add database migrations instead of plain SQL files.
- Add authentication, pagination on the list endpoint and idempotency keys on `POST /transfers`, so retries can't create duplicates.
- Add a simple web page that uses the API.

## What I didn't finish

- A web or mobile front end.
- Local testing of Docker (see above).