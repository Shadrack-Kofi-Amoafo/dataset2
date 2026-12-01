# Free, Supervised AI Course Automation & Study Assistant

A lightweight, modular Python + Playwright assistant for online learning platforms (starting with **LearnAfrica**).

- **No passwords stored:** Uses a local persistent browser profile (`.browser_profile/`, gitignored).
- **Supervised & study-first:** Reads lesson notes and quiz questions, proposes answers with supporting explanations, and lets **you** review and submit answers yourself (never auto-submitting without explicit approval).
- **Zero cost:** Runs locally on Windows 11 with free/open-source tools (`Playwright`, Python, SQLite, and pluggable `llama.cpp` or free-tier LLM APIs).

## Quick Start (Windows 11 — Phase 1)

```powershell
.\setup.ps1
.\.venv\Scripts\python.exe scripts\phase1_login.py
```

Run `phase1_login.py` a second time after logging in to verify your LearnAfrica session persists automatically.

## Professional Computing Quiz (React)

A responsive quiz app for the saved professional-computing lesson questions lives in [`quiz-app/`](quiz-app/). It supports lesson-by-lesson practice, a configurable 1–60 minute countdown, an untimed mode, answer review and locally saved progress.

```bash
cd quiz-app
npm install
npm run dev
```

The root [`render.yaml`](render.yaml) is a Render Blueprint for deploying the quiz as a static site.
