# Study Route — Professional Computing Quiz

A responsive, local-first React quiz app built from the saved professional-computing lesson question banks.

## Features

- Browse questions by lesson or practise across all lessons.
- Choose a short quiz or use the full question bank.
- Set a countdown from 1–60 minutes, or switch the timer off.
- Navigate between questions, see answered progress, and finish when ready.
- Review the score and correct answers after submission.
- Saves only basic quiz stats in the browser's local storage; no account or backend is required.

## Run locally

```bash
cd quiz-app
npm install
npm run dev
```

For a production build:

```bash
npm run build
npm run preview
```

The question bank is generated from `professional computing slides and materials/*questions.txt`:

```bash
python3 scripts/build_question_bank.py
```

## Deploy to Render

The repository includes a root-level `render.yaml` Blueprint for a Render Static Site. In Render, create a **New Blueprint Instance**, connect this GitHub repository and select the branch containing this file. Render will build the app from `quiz-app` and publish its `dist` folder.
