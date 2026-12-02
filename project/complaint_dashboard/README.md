# Complaint Intelligence Dashboard

A Streamlit frontend for customer complaints submitted by text or voice. Every complaint, analysis result and status change goes through the Complaint Management FastAPI backend (described by `openapi.json`).

## Connecting to the backend

The frontend reads the backend address from the `COMPLAINT_API_URL` environment variable. If it is not set, the default is `http://127.0.0.1:8000`.

Start the backend first, then start the dashboard. Set the address only if the backend runs somewhere else:

```powershell
$env:COMPLAINT_API_URL = "http://127.0.0.1:8000"
```

Endpoints the dashboard uses:

| Dashboard action | Backend call |
|---|---|
| Submit text complaint | `POST /complaints/text` (JSON `{"text": ...}`, 3 to 5000 characters) |
| Submit voice complaint | `POST /complaints/audio` (multipart field `file`, up to 25 MB) |
| Load complaints (Overview, Complaints) | `GET /complaints?limit=500` |
| Change status (manager) | `PATCH /complaints/{id}/status` with `received`, `routed`, `in_progress` or `resolved` |

Analysis takes 10 to 25 seconds, so submit calls wait up to 120 seconds, and the assistant waits up to 90 seconds. If the backend cannot be reached, the dashboard shows an error with the address and an empty list.

| Ask the Smart Support Assistant | `POST /rag/ask` (JSON `{"question": ...}`, 3 to 2000 characters) |
| Backend trends (manager Overview) | `GET /dashboard/trends` |
| Model health (manager Overview) | `GET /health` |

The assistant shows a warning when the backend's `mode` value contains the word "mock", because the schema does not list the possible mode values.

Not used yet: `GET /complaints/{id}`, `GET /dashboard/urgent`, `GET /dashboard/agents`.

## Pages and roles

The app opens on a welcome page with two options:

- **Continue as User**: enter a full name. Users can submit a complaint by text or voice and read its analysis.
- **Login as Manager (demo)**: enter a username and password. Managers can see the Overview (with backend trends and model health) and the Complaints page.

| Feature | User | Manager |
|---|---|---|
| Submit Complaint (text or voice) | Yes | No |
| Smart Support Assistant (`POST /rag/ask`) | Yes | No |
| Overview (cards, charts, recent complaints) | No | Yes |
| Complaints (all complaints, search, filters, status updates) | No | Yes |

Demo manager credentials: username `admin`, password `admin123`.

**This sign-in is not security.** The backend has no authentication, so anyone who can reach the API can read every complaint without using this screen. Add authentication to the backend before any real use, and replace the demo credentials in `data/auth.py`.

## Limits that follow from the backend

- **Complaint ownership:** the backend does not store who submitted a complaint, so users cannot see their own complaints. The "My Complaints" page was removed. Managers see all complaints.
- **Assignment:** there is no assignment endpoint, so the dashboard has no assign control. `assigned_queue` is shown only when the backend returns a value.
- **Category, confidence and keywords:** the backend does not return these, so they are not shown. Charts and filters use `department` instead.
- **Trends:** the Overview shows `/dashboard/trends` totals for all complaints in the backend. The charts above are counted from the complaint list, which holds at most 500 complaints.
- **List size:** `GET /complaints` returns at most 500 complaints. Counts on the Overview and Complaints pages cover only those, and the page says so when the limit is reached.
- **Statuses:** the list shows the backend value with a display label (for example `in_progress` shows as "In Progress"). A complaint with status `failed` cannot be updated from the dashboard, because the backend only accepts the four settable statuses.
- **Suggested reply:** shown as returned by the backend in the analysis section, after a submission and in complaint details. If the backend returns none, the dashboard says so.
- **Voice transcript review:** the backend transcribes and analyzes audio in one call, so the transcript cannot be checked before analysis.

## Setup on Windows PowerShell

Run these commands from the `complaint_dashboard` folder.

```powershell
# 1. Create a virtual environment
py -m venv .venv

# 2. Activate it
.\.venv\Scripts\Activate.ps1

# 3. Install the requirements
python -m pip install -r requirements.txt

# 4. Start the app (the backend must already be running)
python -m streamlit run app.py
```

If activation is blocked by the execution policy, run this once and then activate again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

The app opens at http://localhost:8501.

## Project structure

```text
complaint_dashboard/
├── app.py                  # Entry point: sign-in gate and page routing
├── requirements.txt
├── README.md
├── .streamlit/config.toml  # Theme colors
├── data/
│   ├── api_client.py       # All calls to the backend, error messages, response mapping
│   ├── auth.py             # Demo role rules (manager credentials, user name check)
│   ├── session.py          # Role state in st.session_state, logout
│   └── complaint_store.py  # Loads complaints, submissions, status updates, filters
├── components/
│   ├── sidebar.py          # Role-based navigation, current name, logout
│   ├── theme.py            # Color palette: the only place colors are defined
│   ├── styles.py           # CSS, built from theme.py
│   ├── rtl.py              # Right-to-left display for Arabic Markdown
│   ├── metrics.py          # Summary cards
│   ├── charts.py           # Sentiment and department charts
│   ├── tables.py           # Color-coded complaint tables
│   └── analysis_view.py    # Complaint details and analysis results
└── views/
    ├── auth.py             # Welcome page, user name entry, manager sign-in
    ├── overview.py         # Manager
    ├── submit_complaint.py # Both roles
    └── complaints.py       # Manager
```

`views/` holds the pages instead of `pages/`, because Streamlit treats a `pages/` folder as its own multipage navigation, which would clash with the sign-in flow and the sidebar.
