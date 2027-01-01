# FastAPI Cache Toolkit

Cache the result of an async Python function for a fixed number of seconds.
Use a bounded in-memory cache for one process or share results across FastAPI workers through Redis or Valkey.

**Status** · Early alpha · Python 3.10+ · MIT · Install from source

## Try it on GitHub

Open **Actions → Cache tests** and select a run. The test matrix exercises Redis and Valkey.
Expand the unittest step to see individual scenarios, including a FastAPI request, repeat read and deletion.
If the workflow is missing, check that the repository contains `.github/workflows/tests.yml`.

## Example

```python
from fastapi import FastAPI
from fastapi_cache_toolkit import Cache

app = FastAPI()
cache = Cache(namespace="shop:v1")

@cache(ttl=30)
async def price(item_id: int):
    # Replace this sample lookup with your database call.
    return {"id": item_id, "price": 125}

@app.get("/prices/{item_id}")
async def show_price(item_id: int):
    return await price(item_id)
```

After committing a price change, call `await price.invalidate(item_id)`.
The next read recomputes the value. Keep authorization in the route before calling the cached function.

## Run the demo

From the repository root in a Python environment:

```sh
python -m pip install -e ".[demo,redis,test]"
python -m uvicorn examples.app:app
```

Alternatively run `docker compose up --build` for the API and Valkey.
Open [interactive docs](http://127.0.0.1:8000/docs). Call GET /items/7 twice within 30 seconds.
Both responses should have the same generated_ns. DELETE /items/7 and repeat the GET to see a new timestamp.
GET /stats reports local hits and misses. The demo is unauthenticated and intended for local use.

## Contributing

Run `python -m unittest discover -s tests -v`. Set TEST_CACHE_URL to a disposable Redis or Valkey URL for the server test.
For bug reports include Python and server versions, a minimal example and the expected result. Remove credentials.
Please include a regression test with fixes.

[Backend setup, key design and limitations](docs/usage.md) · [MIT license](LICENSE)
