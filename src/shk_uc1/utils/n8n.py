from __future__ import annotations

import json
from urllib import request
from urllib.error import URLError, HTTPError


def trigger_n8n_webhook(url: str, payload: dict, timeout: int = 10) -> tuple[int, str]:
    """
    POST JSON payload to n8n webhook url.

    Returns:
        (status_code, response_body)
    """
    data = json.dumps(payload).encode("utf-8")
    req = request.Request(
        url=url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            return resp.status, body
    except HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        return e.code, body
    except URLError as e:
        raise RuntimeError(f"Failed to call n8n webhook: {e}") from e