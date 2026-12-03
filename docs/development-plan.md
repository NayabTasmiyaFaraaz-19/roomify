# Roomify AI development plan

The sequence below follows the supplied SRS roadmap. Work proceeds phase by phase as the user approves each next step.

| Project phase | Scope | Completion evidence |
| --- | --- | --- |
| 1. Requirements and planning | Confirm scope, user journey, priorities, acceptance criteria, provider capability questions, and risks. | Approved SRS and MVP scope. |
| 2. Environment and initialization | Create repository/virtual environment, dependencies, configuration, secret exclusions, and module skeleton. | App starts locally; secrets excluded from version control. |
| 3. Frontend and UI | Add upload, preferences, processing, results, history, and report screens with placeholder data. | User can navigate a placeholder end-to-end flow. |
| 4. Image upload and processing | Validate file type/content/size/dimensions, decode, resize, preview, and define storage interface. | Valid uploads work; invalid and oversized uploads are rejected. |
| 5. Vision AI and analysis | Select provider; implement adapter, structured response normalization, and failure/manual path. | Analysis works or a tested manual/text fallback is available. |
| 6. Image generation and redesign | Select reference-image-capable provider; build prompts, bound variations, validate outputs, and handle failures. | At least one concept appears when available; fallback path is triggered on failure. |
| 7. Recommendations and budget | Produce categorized suggestions, palette, qualitative space guidance, and transparent estimates. | Recommendations and arithmetic are displayed with assumptions and tests. |
| 8. Database and history | Add SQLAlchemy models/repositories and persist requests, outputs, estimates, and history. | Saved designs can be reopened and deleted. |
| 9. PDF and complete fallback | Build downloadable design reports and complete text-only fallback. | PDF and simulated provider failure scenarios work. |
| 10. Testing, deployment, documentation | Run tests, address defects, configure secrets/storage/hosting, and prepare user/project documentation. | Demonstrable deployment, setup guide, and documented test evidence. |

The SRS estimates about 5–7 weeks with regular effort and some overlap, or 8–10 weeks for a solo developer with limited weekly hours. These are estimates only; provider access, quotas, and debugging can extend them. The SRS places the visual MVP at the end of its Phase 6 and final delivery at the end of Phase 10.

## Phase 1 deliverables in this repository

- Root Streamlit entry point and homepage.
- Modular package skeleton organized around UI, services, provider adapters, repositories, storage, models, and shared utilities.
- Requirements analysis covering FR-001–FR-015 and NFR-001–NFR-016.
- Dependency declaration and local setup instructions.
- Open decisions recorded before provider-dependent implementation.

## Phase 3 UI status

The app has navigable Home, New design, Processing, Comparison, Recommendations and budget, History, and Report screens. Phase-specific sections below describe which workflows are active and which remain placeholders. Draft preferences and unsaved outputs remain in the current Streamlit session; saved history is persisted locally through SQLite.

## Phase 4 image upload status

The New design screen now accepts one JPG/JPEG/PNG photo, applies the configured byte limit, verifies the decoded image format and extension, decodes the image, enforces a configurable pixel ceiling, applies EXIF orientation, and creates a bounded preview. Original and processed files are saved with generated names under local storage and can be removed from the screen. The pixel ceiling (25 million pixels) and preview side limit (2048 pixels) are provisional defaults; review them against the final host and selected AI provider. The browser's MIME value is not trusted as proof of file content. No vision or image-generation API is called in this phase.

## Phase 5 vision-analysis status

Gemini was selected for the initial vision adapter. The project has a Google Gen AI SDK adapter using image input and structured JSON output, a provider-neutral result schema/normalizer, and a configurable model and request timeout. The New design screen requires saved preferences and explicit consent before sending the prepared (resized) photo and optional room observations to Google. Results remain in the current Streamlit session. The default model is `gemini-3.1-flash-lite`, which Google documents as supporting image input and structured output; it can be changed with `ROOMIFY_GEMINI_MODEL`. A user-initiated live request returned structured room observations with this model. A prior request using `gemini-3.8-flash` returned Google's 503 high-demand response. No automated verification has been run. Google API access, quota, pricing, and data handling depend on account tier and current provider terms.

## Phase 6 image-redesign status

The New design screen creates a fixed-template local text concept and can request one or two image variations from the free Qwen Image 2.1 GGUF Space on Hugging Face ZeroGPU after explicit consent. The image service receives the prepared room preview and design prompt; the app sends no billing credentials and stops when the free public service is unavailable. A separate random seed is used for each variation. Images remain in session state until saved; saved variations are stored in a local SQLite child table and displayed beside the original photo in Comparison and History. They are excluded from PDF reports. New design can restore a saved photo, preferences, and variations when session state is unavailable. Older history entries cannot recover variations that were not saved. The free quota, queue availability, external service behavior, image quality, and host file-retention period are not guaranteed. The existing paid Gemini image adapter remains isolated and inactive. FR-005 now has a free hosted prototype; structure preservation is approximate and must be checked by a person. FR-015 has a basic deterministic text-brief prototype, while richer shopping fallback remains future work. No automated verification has been run.

## Phase 7 recommendations and budget status

The Recommendations and budget page now generates local, rule-based furniture, lighting, finishes, accessory, palette, and space guidance from the selected theme and any current room analysis. Palette values are named and include HEX codes. The budget section shows a percentage-based illustrative allocation of the user's entered ceiling (or percentages only when the budget is zero). These are not product prices, quotes, or proof that a plan fits the budget; no catalogue or external API is used. Exact itemized costs, taxes, delivery, labor, regional availability, and verified affordability remain unimplemented. No automated verification has been run.

## Phase 8 design-history status

Design history uses SQLAlchemy with a local SQLite database at `data/roomify_history.sqlite3` by default. Saving is opt-in on the New design page. A saved entry includes a copy of the prepared photo preview, preferences, and any current room analysis, text concept, and recommendations; it makes no provider request. The History page lists saved entries and supports review and confirmed deletion, including the database-stored photo copy. The database path can be changed with `ROOMIFY_HISTORY_DB`. Local SQLite is suitable for this single-user prototype and is not a hosted multi-user or backup solution. No automated verification has been run.

## Phase 9 PDF-report status

The Report page loads locally saved designs, lets the user choose one, prepares a PDF in memory with ReportLab, and offers a browser download. The report includes the saved photo preview, preferences, available room observations, text concept, recommendations, color values, space guidance, and illustrative budget allocation. If a section was absent when the design was saved, it is omitted rather than fabricated. It identifies the report as conceptual and unverified for dimensions, prices, taxes, labor, delivery, and affordability. No image-generation or other provider calls occur. A synthetic sample is rendered for visual inspection; user-generated reports are downloaded from the app. Exact estimates remain unimplemented.

## Phase 10 setup and deployment-readiness status

Windows setup, first-use steps, local data handling, and deployment limitations are documented in `docs/run-and-deploy.md`. README startup instructions explain that Streamlit may select a port other than 8501 and include the test command. Navigation help has been aligned with current functionality. Eight automated service tests pass, covering upload validation/storage, analysis normalization/failure handling, local guidance, SQLite history, and PDF creation. A full manual browser walkthrough and deployment verification have not been run. No host is selected or configured. Deployment requires persistent-storage and privacy review, hosted secret setup, appropriate user isolation if multi-user access is added, and verification on the chosen host.

## Proposed module boundaries

- `roomify_ai/ui`: Streamlit screens and presentation-only state.
- `roomify_ai/services`: workflow orchestration, image validation, recommendations, prompt construction, and budget calculation.
- `roomify_ai/providers`: replaceable adapters for vision, text, and image-generation vendors.
- `roomify_ai/repositories`: SQLAlchemy persistence interfaces and implementations.
- `roomify_ai/storage`: local or object storage operations for images and reports.
- `roomify_ai/models`: domain/database records and validated request/result schemas.
- `roomify_ai/utils`: shared configuration, IDs, and safe error handling.

Provider calls should be isolated from Streamlit UI code. A local SQLite/file-backed configuration is appropriate for development, but it must not be presented as durable hosted storage without checking the deployment platform.
