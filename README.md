# Campus Catalyst — College Event Registration Manager

A browser-based college event registration manager built with **Python and Streamlit**. The interface is written in Python; it does not use hand-written HTML, CSS, or JavaScript.

## Run locally

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Streamlit opens the app in your browser (usually at http://localhost:8501).

## Features

- Dashboard with event and registration totals, charts, and alerts
- Create and list events
- Register participants with validation and duplicate/deadline checks
- Automatic waitlisting when an event is full
- Cancel registrations and automatically promote the earliest waitlisted participant
- Search/filter registrations
- Bulk CSV import with row-level error reporting
- Executive summary and CSV downloads

## Publish a public URL (Streamlit Community Cloud)

1. Create or sign in to a GitHub account.
2. Create a **public** repository, for example `campus-catalyst`.
3. Upload all files and folders from this project to the repository (keep `app.py`, `requirements.txt`, and the `campus_catalyst` package at the repository root).
4. Open https://share.streamlit.io/ and sign in with GitHub.
5. Choose **Create app**, select your repository and branch, and set the main file path to `app.py`.
6. Deploy. Streamlit will provide a public `https://....streamlit.app` URL that you can share.

## Important data note

This version stores its data in a local JSON file in the app's temporary runtime directory. It is suitable for a demo, but Streamlit Community Cloud can replace that filesystem when an app restarts or redeploys. For a real college deployment where registrations must never be lost and multiple staff members need shared data, connect a persistent database (such as Supabase/PostgreSQL) before using it operationally.
