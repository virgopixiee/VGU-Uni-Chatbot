# VGU-Uni-Chatbot
- Our first project as a Group in University
- For Purposes : Helping individuals to reach their necessary informations as accurate as it could provide

  \\ THE TRAILBLAZERS //

## CSE Assistant website

Run from the repository root with Python 3.11 or newer:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/build_pages.py
LLM_PROVIDER=faq python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. The website and chat endpoint share this address.
FAQ mode runs locally without a model key. It answers known questions from the workbook and suggests more precise questions for ambiguous matches. For model-assisted answers to broader questions, select `LLM_PROVIDER=ollama` with a running local model or `LLM_PROVIDER=gemini` with `GEMINI_API_KEY`. See `backend/config.py` for model and URL settings.

The builder reads `data/curated/knowledge_base_v4.xlsx`. The pilot contains 143 FAQs and 13 corpus sections per language (Vietnamese and English). Evaluation and refusal examples stay outside the index. Rebuild and restart after changing the workbook. Check `/api/status` for 312 indexed records.

Run the regression checks with `python -m unittest discover -s tests`. Run the offline benchmark from the repository root with `LLM_PROVIDER=faq python -m scripts.evaluate`.
