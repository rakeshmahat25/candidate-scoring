# Candidate Scoring Dashboard

## Setup & Run
1. Clone repo.
2. Run `docker-compose up --build`
3. Access frontend at http://localhost:5173
4. Login: admin@example.com / admin123 (admin) or register new reviewer.

## API Endpoints (curl examples)

### Register a reviewer
```bash
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"reviewer@test.com","password":"pass"}'
```

### Login
```bash
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@example.com","password":"admin123"}'
```

### List candidates (with filters & pagination)
```bash
curl "http://localhost:8000/api/candidates?status=new&role_applied=Backend&page=1&page_size=20" \
  -H "Authorization: Bearer <token>"
```

### Get candidate detail
```bash
curl http://localhost:8000/api/candidates/1 \
  -H "Authorization: Bearer <token>"
```

### Create candidate (admin only)
```bash
curl -X POST http://localhost:8000/api/candidates/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <token>" \
  -d '{"name":"Alice","email":"alice@example.com","role_applied":"Backend","skills":["Python","FastAPI"]}'
```

### Add score (reviewer only)
```bash
curl -X POST http://localhost:8000/api/candidates/1/scores \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <token>" \
  -d '{"category":"Technical","score":4,"note":"Solid skills"}'
```

### Generate AI summary
```bash
curl -X POST http://localhost:8000/api/candidates/1/summary \
  -H "Authorization: Bearer <token>"
```

### SSE stream for score updates
```bash
curl http://localhost:8000/api/candidates/1/stream \
  -H "Authorization: Bearer <token>"
```

## Debugging Signal: The "All-in-Memory" Filtering Bug

### The Issue
The provided code snippet fetches *all* records from the database (`SELECT * FROM candidates`) and then performs filtering (by status and keyword) and pagination in Python's memory.

```python
all_candidates = db.execute("SELECT * FROM candidates").fetchall()
filtered = [c for c in all_candidates if c["status"] == status]
# ... also filter by keyword in Python ...
offset = (page - 1) * page_size
return filtered[offset : offset + page_size]
```

### Why it matters at scale
1.  **Memory Exhaustion (OOM)**: As the candidate pool grows to thousands or millions, the application will eventually run out of RAM trying to hold the entire table in memory for a single request.
2.  **Network Bottleneck**: Transferring the entire table from the DB server to the App server on every request creates massive unnecessary network latency.
3.  **CPU Inefficiency**: Python's list comprehensions for filtering are significantly slower than optimized database indexes.
4.  **Database Load**: It prevents the database from using its query planner and indexes, forcing a full table scan every time.

### The Correct Approach
Use SQL `WHERE` clauses to filter and `LIMIT`/`OFFSET` for pagination directly in the database query. This ensures only the required 20 records are fetched and transferred.
```python
# Correct approach using SQLAlchemy
query = select(Candidate).where(Candidate.status == status)
query = query.where(Candidate.name.contains(keyword))
query = query.offset((page - 1) * page_size).limit(page_size)
result = await db.execute(query)
```

## Architecture Decision Record

### 1. Choice of FastAPI & Async SQLAlchemy
- **Context**: Need a high-performance, modern Python backend.
- **Decision**: Used FastAPI with `SQLAlchemy` (async mode) and `aiosqlite`.
- **Trade-off**: Async programming adds slightly more complexity than sync code, but it's essential for handling simulated delays (like the 2s AI mock) and streaming (SSE) without blocking the main thread.

### 2. Role-Based Access Control (RBAC) via JWT
- **Context**: Need to distinguish between 'admin' and 'reviewer'.
- **Decision**: Embedded the user role directly into the JWT payload.
- **Trade-off**: Roles are verified on every request. However, if a user's role changes, they must re-login to get a new token. This was chosen for its horizontal scalability (stateless).

### 3. Soft Delete Strategy
- **Context**: "If a candidate is deleted, it must be a soft delete."
- **Decision**: Added a `deleted_at` timestamp to the `Candidate` model. The `DELETE` endpoint updates this field instead of removing the row.
- **Trade-off**: All fetch queries must explicitly filter for `deleted_at is None`. We accepted this to preserve audit trails and historical data.

### 4. Mock AI Summary with Simulated Delay
- **Context**: AI calls are often slow and async.
- **Decision**: Implemented a `POST` endpoint with a 2-second `asyncio.sleep` to simulate real-world behavior, combined with frontend loading states.
- **Trade-off**: Simplifies the architecture for this demo compared to a full Celery/Redis task queue, while still testing the frontend's ability to handle long-running requests.

## Learning Reflection
I tried implementing SSE streaming for score updates – interesting challenge with async polling. Given more time, I'd add WebSockets for real-time collaboration and integrate a real LLM API for summaries.

## Testing
Run backend tests:
```bash
cd backend
pytest tests/test_api.py -v
```