# JhansaCheck

A scam checker for Indian users: paste a message or upload a screenshot and get a verdict, warning signs, link and UPI checks, cited advice in English or Hindi, and help if you already paid.

Author: **Aviyansh Manchanda**. An independent student project, not a government service.

## Run on Windows
1. Install Python 3.12 from python.org. Tick **Add python.exe to PATH**.
2. Unzip the folder.
3. Double-click `run.bat`. The first run needs internet and takes a minute.
4. The site opens in your browser. Close the black window to stop.

## Deploy on Vercel (not yet tried on a real account)
1. Push the contents of this folder to a new GitHub repository.
2. In Vercel: **Add New > Project**, then import it.
3. **Root Directory** `./`, **Framework Preset** FastAPI, leave the build settings at their defaults.
4. Deploy and open `/api/health`. It should show `"ok":true`.

The rate limit is held in memory, so on Vercel it is per server instance, not a hard cap.

## Optional AI explanations
Without these, the site quotes the advisories directly.

- Groq: set `LLM_PROVIDER=groq` and `GROQ_API_KEY` (in Vercel: Settings > Environment Variables; optional `GROQ_MODEL`).
- Local: install Ollama, run `ollama pull qwen2.5:3b`, set `LLM_PROVIDER=ollama`.

On Windows, before `run.bat` in the same window: `set LLM_PROVIDER=groq` and `set GROQ_API_KEY=your-key`. Never put the key in code or Git. Check the provider's current free limits.

## Test
    .venv\Scripts\pip install -r requirements-dev.txt
    .venv\Scripts\python -m playwright install chromium
    .venv\Scripts\python -m pytest -q

## Retrain (needs Git and internet)
    .venv\Scripts\python training\build_pool.py
    .venv\Scripts\python training\train.py
    .venv\Scripts\python training\build_examples.py

The cloned repositories in `data/raw/` are strangers' code: do not run anything from them.
Optional model comparison: `training\get_model.py` (needs Node.js), then `pip install onnxruntime "tokenizers>=0.20,<0.22"`, then `eval_retrieval.py` and `compare_e5.py`.

## Layout
`app.py` API · `jhansacheck/` checking logic · `training/` data and training · `public/` website · `tests/`

Results and limits: [MODEL_CARD.md](MODEL_CARD.md). Data and licences: [DATA.md](DATA.md).

© 2026 Aviyansh Manchanda. MIT License ([LICENSE](LICENSE)); third-party credits in [THIRD_PARTY.md](THIRD_PARTY.md).
