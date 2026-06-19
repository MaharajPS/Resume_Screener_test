# Frontend Documentation

## Overview

The frontend is a React + Vite application for recruiters. It allows a recruiter to paste a job description, upload PDF resumes, run analysis, view ranked candidate cards, inspect score breakdowns, and export results to Excel.

Frontend root:

```text
frontend/
  src/
    App.jsx
    main.jsx
    routes/
      Landing.jsx
      Analytics.jsx
    components/
      CandidateCard.jsx
      CandidateCard.css
      ResultsGrid.jsx
      ResultsGrid.css
      FileUpload.jsx
      ProgressTracker.jsx
      Navbar.jsx
      Footer.jsx
    styles/
      global.css
    utils/
      exportExcel.js
```

## Run Frontend

```bash
cd frontend
npm install
npm run dev
```

Default local URL:

```text
http://localhost:5173
```

## Backend URL

File: `frontend/src/routes/Landing.jsx`

The app uses:

```javascript
const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:5000';
```

For another backend URL, create `frontend/.env`:

```env
VITE_API_URL=http://localhost:5000
```

Restart the Vite dev server after changing `.env`.

## App Routing

File: `frontend/src/App.jsx`

Routes:

```text
/          -> Landing page and upload form
/analytics -> Candidate results page
```

Key code:

```jsx
<Routes>
  <Route path="/" element={<Landing />} />
  <Route path="/analytics" element={<Analytics />} />
</Routes>
```

Explanation:

After analysis completes, `Landing.jsx` navigates to `/analytics` and passes results through route state.

## Landing Page

File: `frontend/src/routes/Landing.jsx`

Purpose:

- Recruiter enters JD.
- Recruiter uploads resumes.
- Sends `multipart/form-data` to FastAPI.
- Shows progress animation while backend processes.
- Navigates to analytics when results arrive.

Key code:

```javascript
const formData = new FormData();
formData.append('job_description', jobDescription);
files.forEach(file => formData.append('resumes', file));

const response = await axios.post(`${API_BASE_URL}/api/analyze`, formData, {
  headers: {
    'Content-Type': 'multipart/form-data',
  }
});
```

Explanation:

The field names match FastAPI:

- `job_description`
- `resumes`

## Analytics Page

File: `frontend/src/routes/Analytics.jsx`

Purpose:

- Receives backend results.
- Normalizes candidate data.
- Provides search, sort, and decision filter.
- Renders `ResultsGrid`.

Candidate normalization:

```javascript
const normalizeCandidate = (candidate, index) => ({
  ...candidate,
  id: candidate.id || `${candidate.name}-${index}`,
  score: getScore(candidate),
  matched_skills: candidate.matched_skills || [],
  missing_skills: candidate.missing_skills || [],
  strengths: candidate.strengths || [],
  weaknesses: candidate.weaknesses || [],
  llm_summary: candidate.llm_summary || candidate.ranking_explanation || '',
});
```

Explanation:

This protects the UI from missing fields and keeps old API shapes compatible.

## Results Grid

Files:

- `frontend/src/components/ResultsGrid.jsx`
- `frontend/src/components/ResultsGrid.css`

Purpose:

- Displays responsive card grid.
- Shows Excel export button.
- Handles empty and loading states.

Grid behavior:

```text
Desktop -> 3 columns
Tablet  -> 2 columns
Mobile  -> 1 column
```

Key code:

```jsx
<div className="results-grid">
  {results.map((candidate, index) => (
    <CandidateCard
      key={candidate.id || `${candidate.name}-${index}`}
      candidate={candidate}
      rank={index}
    />
  ))}
</div>
```

## Candidate Card

Files:

- `frontend/src/components/CandidateCard.jsx`
- `frontend/src/components/CandidateCard.css`

Purpose:

- Shows candidate name.
- Shows overall match score.
- Shows BM25, FAISS, and keyword score breakdown.
- Shows decision badge.
- Shows matched skills in a dropdown.
- Shows AI summary, strengths, and weaknesses.

Score fields:

```javascript
const scoringMetrics = [
  { label: 'BM25', value: getMetric(candidate, 'bm25_score') },
  { label: 'FAISS', value: getMetric(candidate, 'faiss_score') },
  { label: 'Keyword', value: getMetric(candidate, 'keyword_score') },
];
```

Matched skills dropdown:

```jsx
<button
  className="skills-dropdown__trigger"
  type="button"
  onClick={() => setSkillsOpen((value) => !value)}
  aria-expanded={skillsOpen}
>
  <span className="section-label">
    <CheckCircle2 size={15} />
    Matched Skills
  </span>
  <span className="skills-dropdown__meta">
    {matchedSkills.length} found
    {skillsOpen ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
  </span>
</button>
```

Explanation:

Missing skills are no longer shown in the card UI. The recruiter sees positive matches first, with AI summary for gaps.

## Excel Export

File: `frontend/src/utils/exportExcel.js`

Purpose:

- Exports candidate analysis to `.xlsx`.
- Includes score breakdown.
- Removes noisy `Missing Skills` column.
- Wraps long text fields.
- Sets useful column widths.

Exported columns:

```text
Name
Score
BM25 Score
FAISS Score
Keyword Score
Decision
Matched Skills
Summary
Strengths
Weaknesses
```

Key code:

```javascript
const rows = candidates.map((candidate) => ({
  Name: candidate.name,
  Score: candidate.score ?? candidate.final_score ?? candidate.overall ?? 0,
  'BM25 Score': candidate.bm25_score ?? 0,
  'FAISS Score': candidate.faiss_score ?? 0,
  'Keyword Score': candidate.keyword_score ?? 0,
  Decision: candidate.decision,
  'Matched Skills': (candidate.matched_skills || []).join(', '),
  Summary: cleanText(candidate.llm_summary),
  Strengths: (candidate.strengths || []).map(cleanText).join('\n'),
  Weaknesses: (candidate.weaknesses || []).map(cleanText).join('\n'),
}));
```

Explanation:

SheetJS generates the workbook. The export uses wrapped cells and wider columns to avoid the unreadable single-line output.

## Styling

Main style files:

```text
frontend/src/styles/global.css
frontend/src/routes/Landing.css
frontend/src/routes/Analytics.css
frontend/src/components/CandidateCard.css
frontend/src/components/ResultsGrid.css
```

Design style:

- Dark gradient background
- Glassmorphism cards
- Soft borders
- Backdrop blur
- Hover glow
- Smooth transitions
- Responsive card grid

Candidate card CSS example:

```css
.candidate-card {
  border-radius: 24px;
  border: 1px solid rgba(255, 255, 255, 0.2);
  background: linear-gradient(145deg, rgba(255, 255, 255, 0.12), rgba(255, 255, 255, 0.045));
  box-shadow: 0 24px 80px rgba(0, 0, 0, 0.32);
  backdrop-filter: blur(22px);
  transition: transform 220ms ease, box-shadow 220ms ease, border-color 220ms ease;
}
```

## Data Flow

```text
Landing.jsx
  -> POST /api/analyze
  -> backend returns results
  -> navigate('/analytics', { state: { results } })
  -> Analytics.jsx normalizes data
  -> ResultsGrid.jsx maps candidates
  -> CandidateCard.jsx renders each candidate
  -> exportExcel.js exports current results
```

## Troubleshooting

### Axios Network Error

Cause:

Frontend is calling a backend port where FastAPI is not running.

Fix:

Make sure backend runs on port `5000`:

```bash
cd backend
uvicorn app.main:app --port 5000 --reload
```

Or set:

```env
VITE_API_URL=http://localhost:YOUR_BACKEND_PORT
```

### Excel Looks Too Wide

The current export sets column widths and wraps text. If Excel still displays long rows, use:

```text
Home -> Wrap Text
```

### Results Still Show Old Values

Re-run analysis after backend changes. Existing browser route state may contain old API results.

## Production Notes

- Use environment variables for backend URL.
- Keep build artifacts out of source review unless needed.
- Avoid showing raw missing skills to recruiters unless the UX specifically requires gap analysis.
- Consider adding downloadable PDF reports later.

