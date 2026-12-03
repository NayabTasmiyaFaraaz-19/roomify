# Roomify AI

Roomify AI is an academic interior-design prototype. This repository contains a navigable Streamlit UI, local image validation/preview, consent-gated Gemini room analysis, deterministic local design guidance, optional free hosted image variations, opt-in SQLite design history, and locally generated PDF reports. No paid image-generation path is configured. Product price calculations have not been implemented.

## Requirements

- Python 3.10 or newer (the pinned Gemini SDK range supports Python 3.15)
- pip
- A Gemini API key only if you choose to run room analysis (check current account pricing and limits)

## Install and run

Open PowerShell in the project root. If `.venv` already exists, you can skip its creation command and run the remaining setup commands:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

To enable optional Gemini room analysis, create your local settings file once:

```powershell
Copy-Item .env.example .env
notepad .env
```

Create a key in [Google AI Studio](https://aistudio.google.com/api-keys), paste it after `GEMINI_API_KEY=` in Notepad, save, then restart Streamlit. The local text concept needs no API key and makes no external request. Room analysis contacts Google only after you opt in. Image variations use a separate free hosted service and separate photo-transfer consent; no API key or billing credentials are used for image generation. Leave the Gemini key blank to use local photo handling and text guidance without room analysis.

These commands call the virtual environment directly, so PowerShell's script execution policy does not need to be changed. If you prefer to activate it first, use:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Streamlit prints a **Local URL** in the terminal. It is usually `http://localhost:8501`; if that port is busy, Streamlit may choose another, such as `8502`. Open the exact URL shown, and keep the PowerShell window open while using the app. Press `Ctrl+C` in that window to stop it. See [`docs/run-and-deploy.md`](docs/run-and-deploy.md) for more instructions and deployment limits.

## Automated checks

Run the local service tests from the project root:

```powershell
.\.venv\Scripts\python.exe -m pytest -q --basetemp=.pytest-tmp
```

These checks cover image validation/storage, room-analysis response normalization and safe provider failure handling, local design guidance, SQLite history save/list/delete, and PDF creation. They do not call Gemini and do not replace a browser walkthrough or deployment verification.

## Project layout

```text
Roomify_project/
├── app.py                       # Streamlit entry point
├── requirements.txt             # SRS-aligned Python dependencies
├── README.md                    # Setup and run instructions
├── .env.example                 # Optional local configuration template
├── app_pages/                   # Streamlit screen scripts
│   ├── home.py
│   ├── new_design.py
│   ├── processing.py
│   ├── results.py
│   ├── recommendations.py
│   ├── history.py
│   └── report.py
├── docs/
│   ├── requirements-analysis.md # Functional and non-functional scope
│   ├── development-plan.md      # Proposed phased delivery plan
│   └── run-and-deploy.md        # Windows setup, local use, and deployment limits
└── roomify_ai/
    ├── config/                  # Environment-based settings
    ├── ui/                      # Shared Streamlit UI helpers
    ├── services/                # Application and domain logic
    ├── providers/               # AI provider adapters
    ├── repositories/            # Database access
    ├── storage/                 # Image and report storage
    ├── models/                  # Data models and schemas
    └── utils/                   # Shared validation/helpers
```

The image upload service lives in `roomify_ai/services/image_processing.py`; the provider-neutral analysis contract is in `roomify_ai/providers/vision/` and `roomify_ai/models/room_analysis.py`.

The vision-analysis provider interface and Gemini adapter are active. The image-generation adapter is retained as inactive exploratory code and is not called by the UI. The app does not contact Gemini merely by loading the page. Room analysis requires its separate disclosure and opt-in; text concept, recommendations, and PDF reports are local. Designs are saved only after you choose **Save design to history**.

## Configuration and secrets

Local settings are documented in `.env.example`. Copy it to `.env` if you want to configure Gemini or override development defaults. Get a key from [Google AI Studio](https://aistudio.google.com/api-keys), open `.env` in the project root, and set `GEMINI_API_KEY=your_key`. Keep it on your computer; never paste it into chat or commit it. Restart Streamlit after changing `.env`.

The default analysis model is `gemini-3.1-flash-lite`; `ROOMIFY_GEMINI_MODEL` and `ROOMIFY_VISION_TIMEOUT_MS` can override its settings. The local text concept uses a fixed template and does not send room details to a provider. Optional image variations use the public [Qwen Image 2.1 GGUF Studio Hugging Face Space](https://huggingface.co/spaces/devalenya/qwen-image-2-1-studio) over its free shared ZeroGPU service. Each request requires a separate consent checkbox. The photo and design prompt leave the computer for processing. The Space's project notes say uploaded and generated files are temporary and its cached files expire after 24 hours. Do not upload photos you consider private. The app makes anonymous requests without a billing token; when the free public service is unavailable or its allowance is exhausted, generation fails and there is no paid fallback. Hugging Face currently lists 2 GPU minutes per day for unauthenticated ZeroGPU use; this shared allowance may be exhausted. See [ZeroGPU quotas](https://huggingface.co/docs/hub/spaces-zerogpu). Generated images remain in the current Streamlit session until you save them; saved variations are stored in SQLite history and are not added to PDF reports. Check [Google's current Gemini API pricing and data-use terms](https://ai.google.dev/gemini-api/docs/pricing) before using the optional analysis feature, and use a photo you are comfortable submitting.

Validated uploads are stored locally under `data/uploads/`. When you opt in to save a design, a copy of the prepared photo, preferences, available text results, and any generated images are stored in `data/roomify_history.sqlite3`. Use History to compare before-and-after images, download variations, restore a saved design to New design, or delete saved entries. Use Report to generate a PDF from a saved entry; generated images are not included in the PDF. The New design page's **Remove saved photo** button deletes the current working upload files; saved history copies remain until their entries are deleted. These local files are ignored by Git and are not durable backups.

## Scope notes

This is an academic decision-support prototype. The text concept is rule-based and general. Generated images are visual concepts, not measured layouts, architectural drawings, or verified product previews. PDF reports reproduce saved prototype data and do not supply verified prices or construction drawings. See the analysis and plan in `docs/` for implemented scope and remaining SRS requirements.
