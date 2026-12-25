"""Grouped cross-validation on conversational development phrases only."""

from backend.app.assistant.hybrid16 import GROUPS, suggest
from backend.app.assistant.query import Request, parse
from fastapi import HTTPException

for method in ("word", "char", "both", "rules"):
    counts = [0, 0, 0]
    for label, groups in GROUPS.items():
        for i, group in enumerate(groups):
            for q in group:
                if method == "rules":
                    try:
                        result = ",".join(parse(Request(question=q)).topics)
                    except HTTPException:
                        result = None
                else:
                    result = suggest(q, method, i)
                counts[0 if result == label else 1 if result else 2] += 1
    print(method, counts)
