# Contributing

Set up the app as described in the [README](README.md#run-without-docker).

Before opening a pull request:

```sh
cd backend && pip install -r requirements-dev.txt && ruff check . && pytest
cd ../frontend && npm ci && npm run build
```

- `backend/app/schema.py` parses CSV, `render.py` draws, `main.py` is the API.
- Edge colors are defined in `render.py` and repeated in `frontend/src/Legend.jsx`.
- Never commit a real database schema. Use `samples/` for made-up examples only.
