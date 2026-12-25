# Optional local explanation ordering

This Mac reported Apple M1 arm64, 8 GiB physical memory, 36 GiB available disk and memory_pressure reporting 33% system-wide free at inspection. That percentage fluctuates and is not a guaranteed allocation. Neither ollama nor llama-cli was on PATH. Standard Ollama, LM Studio and Hugging Face model directories were absent. Other locations were not exhaustively searched.

Keep deterministic mode for regular use alongside Docker, Wine and forward collection. If separately approved, try the quantized [Qwen2.5 1.5B package](https://ollama.com/library/qwen2.5:1.5b) with [Apache 2.0 upstream weights](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct). A smaller 0.5B class model would leave more headroom but needs adapter changes and validation. llama.cpp is a possible manual alternative. Larger models risk memory pressure on this host.

No installation or download is part of startup. If the runtime and named local weights are already installed, quit other Ollama instances, use [local-only configuration](https://docs.ollama.com/faq) and start separately.

```sh
OLLAMA_NO_CLOUD=1 OLLAMA_HOST=127.0.0.1:11434 ollama serve
# separate terminal
AURUM_LOCAL_LENS=1 .venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8012
```

Check Optional local lens. Only the first explanation can be reordered. The adapter sends generic explanatory snippets and IDs to the fixed loopback address. It never sends user prompts or raw data. It accepts one matching ID only. Missing weights, malformed output, fewer than two choices or a three-second socket timeout use deterministic output. Unset AURUM_LOCAL_LENS and restart the API to disable. No real inference benchmark was possible.
