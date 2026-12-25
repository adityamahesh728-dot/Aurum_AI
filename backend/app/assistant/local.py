"""Optional loopback-only explanatory lens. Model prose is never displayed."""

import http.client, json, os


def lens(options: dict[str, str]) -> str | None:
    if os.getenv("AURUM_LOCAL_LENS") != "1" or len(options) < 2:
        return None
    conn = http.client.HTTPConnection("127.0.0.1", 11434, timeout=3)
    try:
        payload = dict(
            model="qwen2.5:1.5b",
            stream=False,
            keep_alive=0,
            options=dict(num_ctx=512, num_predict=24, temperature=0, num_thread=2),
            format={
                "type": "object",
                "properties": {"first": {"type": "string", "enum": list(options)}},
                "required": ["first"],
            },
            prompt="Pick the most helpful beginner explanation to show first. Return its key as first. "
            + json.dumps(options),
        )
        conn.request(
            "POST",
            "/api/generate",
            json.dumps(payload),
            {"Content-Type": "application/json"},
        )
        r = conn.getresponse()
        if r.status == 200:
            obj = json.loads(json.loads(r.read(8192))["response"])
            if (
                isinstance(obj, dict)
                and list(obj) == ["first"]
                and obj["first"] in options
            ):
                return obj["first"]
    except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError):
        pass
    finally:
        conn.close()
    return None
