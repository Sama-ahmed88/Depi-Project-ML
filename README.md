# Sada — Complaint Intelligence Website

This is the coded front-end version of the supplied Sada UI/UX. The page layouts,
colors, typography, visual effects, cards, sample content, and charts are based on
the supplied six-page PDF and original design export.

## Pages

- `index.html` — complaint intake and analysis
- `dashboard.html` — manager dashboard, queue filters, trends, agent quality, drift simulation
- `complaint.html` — complaint detail, transcript, model findings, suggested reply

## Run locally

You need Python 3 installed.

1. Extract this folder.
2. Open a terminal inside the folder.
3. Run:

   ```bash
   python -m http.server 8000
   ```

4. Open http://localhost:8000

## What's interactive

- The complaint examples fill the input and trigger the sample analysis animation.
- Type/paste and upload-call tabs switch between input modes.
- The audio upload control accepts WAV, MP3, and M4A files locally.
- Dashboard urgency filters update the queue.
- The drift simulation changes the model-monitoring indicators.
- Complaint detail actions support demo approval, editing, reassignment, and routing.

## Important implementation note

This is a front-end prototype using the sample data shown in the supplied design.
The analysis results are simulated; the project does not yet connect to a real
Whisper transcription service, classification model, retrieval database, or
FastAPI backend. The selected audio file stays in the browser and is not uploaded.
Connect those services to make complaint processing real.

The `_runtime` folder is the renderer required by the original design export.
Do not remove it.
