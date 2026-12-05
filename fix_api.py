with open('C:/Users/Lalit/OneDrive/Desktop/TY/EDI/Project/Corvus/Corvus/api/app.py', 'r') as f:
    content = f.read()

old = '''def _clear_login_throttle(client: str) -> None:
    _login_attempts.pop(client, None)


@app.middleware("http")
async def metrics_middleware(request: Request, call_next):'''

new = '''def _clear_login_throttle(client: str) -> None:
    _login_attempts.pop(client, None)


# ---------------------------------------------------------------------------
# API rate limiting (brute-force guard for all API endpoints)
# ---------------------------------------------------------------------------

API_RATE_LIMIT = 100  # requests per minute per client
API_RATE_WINDOW_SECONDS = 60
_api_requests: dict[str, list[float]] = {}


def _throttle_api(client: str) -> None:
    """Rate limit API requests to prevent abuse.

    Applies to all API endpoints except /health (which should always be
    accessible for monitoring).
    """
    now = time.monotonic()
    recent = [
        seen for seen in _api_requests.get(client, []) if now - seen < API_RATE_WINDOW_SECONDS
    ]
    if len(recent) >= API_RATE_LIMIT:
        _api_requests[client] = recent
        raise HTTPException(
            status_code=429,
            detail="too many requests, try again later",
            headers={"Retry-After": str(API_RATE_WINDOW_SECONDS)},
        )
    recent.append(now)
    _api_requests[client] = recent


# ---------------------------------------------------------------------------
# Auth routes (Phase 8-01)
# ---------------------------------------------------------------------------


@app.middleware("http")
async def metrics_middleware(request: Request, call_next):'''

if old in content:
    content = content.replace(old, new)
    with open('C:/Users/Lalit/OneDrive/Desktop/TY/EDI/Project/Corvus/Corvus/api/app.py', 'w') as f:
        f.write(content)
    print('Successfully updated api/app.py')
else:
    print('Could not find the text to replace')
    # Debug: show what's around _clear_login_throttle
    idx = content.find('_clear_login_throttle')
    if idx >= 0:
        print(repr(content[idx:idx+300]))