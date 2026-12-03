# Run and deployment notes

## Start Roomify AI on Windows

1. Open PowerShell and move into the project folder:

   ```powershell
   cd "C:\Users\Admin\OneDrive\Desktop\Roomify_project"
   ```

2. Install or update dependencies when setting up the project or after `requirements.txt` changes:

   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

3. Start Streamlit:

   ```powershell
   .\.venv\Scripts\python.exe -m streamlit run app.py
   ```

4. Open the **Local URL** printed in PowerShell. Streamlit may use port 8501 or choose another port such as 8502 if 8501 is already occupied. Use the URL shown in your own terminal.

Keep the PowerShell window open while using Roomify AI. Press `Ctrl+C` in that window to stop the server. If the terminal says `python` or `py` is not recognized, the commands above use the project virtual environment directly and do not require the global launcher.

## First-use walkthrough

1. On **New design**, choose a JPG or PNG, then choose **Validate and save photo**.
2. Enter room notes, theme, budget, and optional instructions. Choose **Save draft preferences**.
3. Optionally use Gemini room analysis after reviewing the disclosure and checking your account's current pricing and limits.
4. Choose **Create free text concept** for local theme-based text guidance.
5. Optionally request image variations from the free public Qwen Image 2.1 Space on the New design page. Review the photo-transfer disclosure first. The shared anonymous quota is limited; when unavailable, generation stops without a paid fallback. The Space's project notes say cached files expire after 24 hours; do not send private photos.
6. Open **Recommendations and budget**, then choose **Create local recommendations**. Budget allocations are examples, not item prices or an estimate.
7. Return to **New design** and choose **Save design to history** after generating images. This stores a copy of the prepared photo, preferences, local text results, and generated image variations in `data/roomify_history.sqlite3`.
8. Review or delete entries in **History**. To download a PDF, open **Report**, select a saved design, choose **Prepare PDF report**, then choose **Download PDF report**.

The free text concept, recommendations, local database actions, and PDF generation make no provider calls. Saving a history entry requires your explicit click. Gemini room analysis and hosted image generation each require separate consent. Gemini sends its prepared photo and room notes to Google; image generation sends the prepared photo and design prompt to the Hugging Face Space. Provider quotas and availability can change.

## Local data and privacy

- Working uploads are stored under `data/uploads/` until removed. If the app closes before removal, delete the working files from that folder manually.
- Each history row stores a separate copy of the prepared photo and a snapshot of its preferences and available results in `data/roomify_history.sqlite3`.
- Removing a working photo does not delete saved history copies. Delete the corresponding entries from **History** to remove those copies.
- `.env`, uploaded photos, and the local database are ignored by Git. The database is not a backup and is not encrypted by this application.
- Do not share the local database or uploaded photos unless you intend to share their contents.

## Deployment readiness

No hosting provider is configured. Before deployment, select a host and verify that it supports persistent writable storage for both the database and photos. Some hosted app filesystems reset on restart or redeployment; if so, SQLite and local uploads are not durable. A hosted multi-user version also needs authentication, per-user data isolation, retention/deletion rules, provider privacy review, and secret configuration in the host's secret manager. Do not deploy the local prototype as a multi-user service without those changes.

## Verification status

Eight automated service tests pass for the currently implemented local services. They do not test the live Gemini integration, browser UI, or deployment. Before a final project demonstration, manually walk through the first-use flow above, including an invalid upload, saving and deleting a history entry, and downloading a PDF. Record the result and environment in the project report; do not claim that a step passed until you have run it.
