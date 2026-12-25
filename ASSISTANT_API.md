# Assistant API v1

POST /api/assistant accepts JSON on the local FastAPI server. No SQL, tool name, URL, account ID or server file parameter is accepted.

```json
{"question":"Where is the nearest resistance?","context":{"mode":"strict","frame":"M15","cutoff":null},"advanced":false,"enhance":false}
```

Supply the previous response context on follow-up. The question limit is 400 characters. Valid frames are M1, M5, M15, H1 and H4. Use strict or research and an optional integer UTC epoch second after the holdout. The assistant-1 response contains summary, context, as_of, status, expanded, inference, up to 120 chart bars and evidence. See [grounding](EVIDENCE_GROUNDING.md) and the local OpenAPI schema.

422 requests clarification or rejects an unsupported selection. 429 means busy, 499 disconnected, 503 unverifiable and 504 timed out after roughly 15 seconds. The serialized response limit is 200,000 characters. Bind to loopback only. This is a single-user local API without remote authentication.
