# URL Shortening Service (Python)

A local URL shortener built with FastAPI, SQLAlchemy, SQLite, and a small HTML/CSS/JS dashboard.

## Features
- Shorten valid HTTP/HTTPS URLs
- Optional custom short codes (3–12 chars)
- SQLite persistence and indexed short-code lookup
- HTTP 307 redirects
- Click counter
- REST API and interactive Swagger docs
- Browser dashboard

## Requirements
Python 3.11+ recommended.

## Run on Windows (VS Code / PowerShell)
```powershell
# From this project directory
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
uvicorn app:app --reload
```
If PowerShell blocks activation, run:
```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m uvicorn app:app --reload
```

Open:
- Dashboard: http://127.0.0.1:8000
- API docs: http://127.0.0.1:8000/docs

The database file `urls.db` is created automatically in the project folder.

## API endpoints
| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/shorten` | Create a short URL |
| GET | `/api/urls` | List saved URLs |
| GET | `/api/urls/{code}` | Get URL info and clicks |
| GET | `/{code}` | Redirect to the original URL (307) |

### Example request
```json
{
  "url": "https://www.example.com/a/very/long/path",
  "custom_code": "example1"
}
```
`custom_code` is optional. Leave it out for automatic code generation.

### Test with curl
```bash
curl -X POST http://127.0.0.1:8000/api/shorten \
  -H "Content-Type: application/json" \
  -d "{\"url\":\"https://www.example.com/a/very/long/path\"}"
```

## Notes
This is a development/local project. For public production deployment, configure HTTPS, rate limiting, abuse prevention, and a production database such as PostgreSQL.
