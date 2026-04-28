# Bitespeed Backend Task: Identity Reconciliation

This is the backend service designed for the Bitespeed Identity Reconciliation assessment. It exposes a `/identify` endpoint that links customer contacts across multiple purchases based on shared email addresses or phone numbers.

## Tech Stack
- **Framework**: FastAPI (Python 3.11+)
- **Database**: PostgreSQL
- **ORM**: Async SQLAlchemy 2.0
- **Validation**: Pydantic V2

## Setup & Running

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure Database**: Create a `.env` file with your PostgreSQL database URL, or set the `DATABASE_URL` environment variable:
   ```bash
   DATABASE_URL=postgresql+asyncpg://postgres:password@localhost:5432/bitespeed
   ```

3. **Start the Server**:
   ```bash
   uvicorn app.main:app
   ```

The endpoint will be available at `http://127.0.0.1:8000/identify`.

---

## Core Logic & Testing Steps

The service perfectly handles primary and secondary contact merging. Here are the core testing steps you can verify:

**Step 1: New customer (creates primary)**
```json
{"email": "test1@gmail.com", "phoneNumber": "+919876543210"}
```
> **Expected**: New primary contact created; returns an empty `secondaryContactIds` array.

**Step 2: Same request again (no duplicate)**
```json
{"email": "test1@gmail.com", "phoneNumber": "+919876543210"}
```
> **Expected**: Exact same response as Step 1. No duplicate database row is created.

**Step 3: Same phone, new email (creates secondary)**
```json
{"email": "test2@gmail.com", "phoneNumber": "+919876543210"}
```
> **Expected**: Secondary contact created because the phone number matches but the email is new. The response returns both emails, with the primary's email appearing first.

**Step 4: Query by phone only**
```json
{"phoneNumber": "+919876543210"}
```
> **Expected**: Same consolidated response as Step 3. The service pulls the entire linked group.

**Step 5: Query by email only**
```json
{"email": "test2@gmail.com"}
```
> **Expected**: Same consolidated response as Step 3. The service maps the secondary email back to the primary and returns the full group.

**Step 6: Create second separate primary**
```json
{"email": "test3@gmail.com", "phoneNumber": "+919812345678"}
```
> **Expected**: A brand new primary contact is created since there is no intersection with previous groups.

**Step 7: Merge two primaries**
```json
{"email": "test1@gmail.com", "phoneNumber": "+919812345678"}
```
> **Expected**: A new link is established between the two primary groups. The older primary survives, the newer primary becomes a secondary, and all contacts are consolidated under a single response.
