# SRS requirements analysis

This analysis summarizes the supplied Roomify AI SRS. It is a scope reference, not a claim that every capability exists in the current code. Implementation proceeds phase by phase as the user approves each next step.

## Functional requirements

| ID | Requirement | Priority | Planned behavior |
| --- | --- | --- | --- |
| FR-001 | Room image upload | High | Accept one JPG/JPEG/PNG photo; validate extension, content, decode, size, and provide preview/errors. |
| FR-002 | AI room analysis | High | Return structured visible-room attributes via a vision provider; allow recovery/manual notes on failure. |
| FR-003 | Theme selection | High | Offer configured themes and validate the selected value. |
| FR-004 | Custom budget | High | Accept a non-negative amount and supported currency with field-level validation. |
| FR-005 | AI room redesign | High | Request a conceptual image using source photo, theme, budget context, and prompt; surface failure and fallback. |
| FR-006 | Multiple variations | Medium | Request bounded alternatives where provider capability, quota, and budget permit; disclose partial failures. |
| FR-007 | Before/after comparison | High | Clearly label and display original and generated concepts. |
| FR-008 | Custom design prompt | Medium | Accept optional bounded natural-language instructions and enforce application constraints. |
| FR-009 | Shopping recommendations | High | Show categorized furniture, lighting, finish, and accessory suggestions with rationale and optional cost. |
| FR-010 | Budget estimation | High | Calculate itemized totals, contingency, unknown costs, budget-fit, and assumptions; label estimates as indicative. |
| FR-011 | Color palette | Medium | Suggest coordinated named/HEX colors and usage; validate HEX values. |
| FR-012 | Space optimization | Medium | Give qualitative placement/circulation advice and clearly state assumptions; no unsupported precision. |
| FR-013 | Design history | Medium | Save, revisit, and delete designs when persistence is configured; never claim a failed save succeeded. |
| FR-014 | PDF report | Medium | Produce a downloadable report with summary, imagery, recommendations, and estimate. |
| FR-015 | Text fallback | High | Provide a clearly identified text brief and shopping suggestions when image generation is unavailable, using deterministic templates if needed. |

## Non-functional requirements

The SRS identifies the following proposed targets and controls. Numerical targets are not measured guarantees and require validation on the chosen host.

| ID | Area | Requirement / target |
| --- | --- | --- |
| NFR-001 | Performance | Validate and preview a normal upload under the configured limit within 5 seconds, excluding network upload time. |
| NFR-002 | AI latency | Show progress and allow recovery for long provider calls; use provider timeouts and status messages. Provider generation time is not guaranteed. Avoid duplicate submissions during work. |
| NFR-003 | Reliability | An external AI failure must not crash the application; preserve text fallback where possible. |
| NFR-004 | Availability | Aim for 99% monthly availability only if the selected student hosting platform supports it; this is not an SLA. |
| NFR-005 | Security | Keep secrets in environment/platform secret storage; never expose them in logs or client output. |
| NFR-006 | Privacy | Explain image processing/retention and support deletion of saved designs where persistence exists. |
| NFR-007 | Usability | A first-time user should complete a basic redesign without technical instructions. |
| NFR-008 | Accessibility | Clear labels, contrast, keyboard operation, and text alternatives; aim toward WCAG 2.1 AA principles. |
| NFR-009 | Maintainability | Separate providers, storage, and business logic behind modules/adapters; keep configuration out of hard-coded logic. |
| NFR-010 | Compatibility | Support current major desktop/mobile browsers supported by the selected Streamlit version. |
| NFR-011 | Scalability | Bound image sizes, request counts, and variation counts; review architecture before scaling beyond the prototype. |
| NFR-012 | Data integrity | Use unique IDs and validated relationships; never report failed persistence as success. |
| NFR-013 | Image processing | Enforce configurable file-size and pixel limits and safely decode uploads; 10 MB is an initial proposal. |
| NFR-014 | Error handling | Give actionable errors without stack traces, secrets, or provider internals; keep sanitized diagnostics. |
| NFR-015 | Budget transparency | Label all estimates indicative, show currency and assumptions, and identify unknown/unpriced items. |
| NFR-016 | Portability | Declare dependencies and setup steps so a clean Python environment can recreate the project. |

## Required technology and dependencies

The SRS recommends Python 3.x and Streamlit for a modular-monolith prototype; Pillow for safe image handling; `requests` for provider HTTP calls where SDKs are not chosen; `python-dotenv` for local configuration; SQLAlchemy with SQLite for prototype persistence; ReportLab for PDFs; and pytest for unit/service testing. Gemini is selected for both vision analysis and image editing/generation, using the `google-genai` SDK. The image-generation model currently has no free tier and requires a separate in-app consent action that explains possible charges. A text-generation provider remains to be selected. Git is the version-control tool; Streamlit AppTest is an optional UI testing tool.

The current `requirements.txt` contains the proposed Python packages plus the `google-genai` SDK for optional room analysis. The first release calls service functions directly from Streamlit; the SRS REST endpoints are future logical contracts, not a requirement to build a separate API server for the MVP. Paid image generation remains disabled. A separate free public Hugging Face Space can generate image variations after explicit consent; the local text concept does not use an AI provider.

## Constraints and limitations from the SRS

- A single room photograph cannot reliably provide exact dimensions or hidden structural details.
- AI-generated images may alter geometry, omit items, or introduce inconsistencies; label them conceptual.
- Theme and budget influence a concept but do not guarantee every depicted item is affordable.
- Costs vary by region, labor, quality, tax, and supplier; do not imply live/verified prices without a catalog source.
- Provider availability, cost, quotas, supported reference-image editing, data retention, and terms remain external dependencies.
- Local files and SQLite may be ephemeral on hosted platforms; durable history needs persistent storage.
- Authentication is optional for a local single-user prototype; do not imply multi-user isolation without ownership checks.
- Production use needs a reviewed privacy notice, provider terms review, secure persistent storage, and stronger access controls.

## Unresolved decisions before dependent phases

1. Gemini is selected for vision analysis; image generation is currently disabled. Confirm model availability, billing, quota, latency, data use, and retention before using analysis or changing provider settings.
2. Confirm supported Python version and dependency pins after provider SDK compatibility is known.
3. Confirm theme list, budget input range, INR as the initial currency, and whether currency choices are needed.
4. Confirm the provisional upload limits currently used by the local prototype (10 MB, 25 million pixels, and 2048 pixels on the longest preview side) against provider and hosting limits.
5. Decide estimate assumptions and sources, contingency policy, and whether users can edit line items.
6. Select local/hosted database and file storage, retention/deletion periods, and any user/session identity model.
7. Select deployment target and confirm secrets, persistence, resource, and availability constraints.

## Current implementation status

The project scaffold, dependency declaration, setup guide, requirements analysis, and development plan are in place. FR-001 has local upload validation and deletion. FR-002 has consent-gated Gemini structured analysis; the user has demonstrated a successful live request. Paid image generation for FR-005/FR-006 is disabled at the user's request and remains unimplemented. The current local text concept is a basic deterministic FR-015 fallback and does not generate an image. Phase 7 adds qualitative rule-based suggestions, a named HEX palette, space guidance, and percentage-based example budget allocation for FR-009, FR-011, FR-012, and part of FR-010. No product catalog, item prices, itemized estimate, contingency calculation, or verified budget fit is provided. Phase 8 adds opt-in SQLite persistence of saved design snapshots, prepared photo copies, preferences, and available text results; history can be reviewed and deleted locally. Phase 9 adds a local PDF report generated from a saved entry, with absent information omitted and costs and drawings labeled as unverified. Phase 10 documents local setup, manual walkthrough steps, and deployment limits; eight focused service tests pass, while the full browser walkthrough and deployment are still pending. Authentication, multi-user isolation, backups, and exact budget estimates remain unimplemented.
