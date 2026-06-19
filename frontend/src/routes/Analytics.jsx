import React, { useEffect, useMemo, useRef, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import gsap from 'gsap';
import { Filter, Inbox, Search } from 'lucide-react';
import ResultsGrid from '../components/ResultsGrid';
import './Analytics.css';

const MOCK_DATA = [
  {
    id: 'mock-1',
    name: 'john_doe_resume.pdf',
    score: 88,
    decision: 'SHORTLIST',
    matched_skills: ['python', 'fastapi', 'aws', 'postgresql'],
    missing_skills: ['kubernetes'],
    llm_summary: 'Strong backend candidate with clear API experience and cloud familiarity. The profile aligns well with the role, with only a small infrastructure gap.',
    strengths: ['Strong Python and FastAPI background', 'Relevant database and cloud exposure'],
    weaknesses: ['Kubernetes experience is not clearly visible'],
  },
  {
    id: 'mock-2',
    name: 'jane_smith_cv.pdf',
    score: 68,
    decision: 'REVIEW',
    matched_skills: ['react', 'typescript', 'api'],
    missing_skills: ['faiss', 'bm25'],
    llm_summary: 'Good general engineering profile with frontend and API strengths. Needs review for search-ranking and ML retrieval requirements.',
    strengths: ['Modern frontend stack', 'API integration experience'],
    weaknesses: ['Semantic ranking experience is unclear', 'Search tooling depth needs validation'],
  },
  {
    id: 'mock-3',
    name: 'sam_wilson_resume.pdf',
    score: 43,
    decision: 'REJECT',
    matched_skills: ['git'],
    missing_skills: ['python', 'fastapi', 'faiss', 'llm'],
    llm_summary: 'The resume has limited overlap with the job description. It may fit a more junior or unrelated opening.',
    strengths: ['Basic development tooling exposure'],
    weaknesses: ['Core backend skills are missing', 'AI retrieval experience is not present'],
  },
];

const getScore = (candidate) => Number(candidate.score ?? candidate.final_score ?? candidate.overall ?? 0);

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

const Analytics = () => {
  const location = useLocation();
  const navigate = useNavigate();
  const dashboardRef = useRef(null);

  const [searchTerm, setSearchTerm] = useState('');
  const [sortBy, setSortBy] = useState('score');
  const [decisionFilter, setDecisionFilter] = useState('ALL');

  const hasData = Boolean(location.state?.results?.length);

  const baseData = useMemo(() => {
    const source = hasData ? location.state.results : MOCK_DATA;
    return source.map(normalizeCandidate);
  }, [hasData, location.state]);

  const processedData = useMemo(() => {
    return baseData
      .filter((candidate) => candidate.name.toLowerCase().includes(searchTerm.toLowerCase()))
      .filter((candidate) => decisionFilter === 'ALL' || candidate.decision === decisionFilter)
      .sort((a, b) => {
        if (sortBy === 'name') return a.name.localeCompare(b.name);
        return getScore(b) - getScore(a);
      });
  }, [baseData, decisionFilter, searchTerm, sortBy]);

  useEffect(() => {
    if (dashboardRef.current) {
      gsap.fromTo(
        dashboardRef.current.children,
        { y: 26, opacity: 0 },
        { y: 0, opacity: 1, duration: 0.65, stagger: 0.08, ease: 'power3.out' },
      );
    }
  }, [hasData]);

  if (!hasData && !MOCK_DATA.length) {
    return (
      <div className="analytics-page empty-state container">
        <div className="glass-card flex-center empty-card">
          <Inbox size={64} className="empty-icon text-secondary" />
          <h2>No Analysis Data Found</h2>
          <p className="text-secondary">Upload resumes and run the analyzer to see candidate cards.</p>
          <button className="btn-primary" style={{ marginTop: '24px' }} onClick={() => navigate('/')}>Go to Analyzer</button>
        </div>
      </div>
    );
  }

  return (
    <div className="analytics-page container" ref={dashboardRef}>
      <div className="dashboard-header flex-between">
        <div>
          <h2 className="section-title">Candidate Insights</h2>
          <p className="text-secondary">Glassmorphism cards ranked by hybrid BM25, semantic, and skill-match scoring.</p>
        </div>
        {!hasData && (
          <button className="btn-secondary" type="button" onClick={() => navigate('/')}>
            Run Analyzer
          </button>
        )}
      </div>

      <div className="filter-bar glass-card flex-between">
        <div className="search-box">
          <Search size={20} className="search-icon" />
          <input
            type="text"
            placeholder="Search candidates by name..."
            value={searchTerm}
            onChange={(event) => setSearchTerm(event.target.value)}
          />
        </div>

        <div className="control-group">
          <div className="sort-box">
            <Filter size={18} className="sort-icon" />
            <select value={sortBy} onChange={(event) => setSortBy(event.target.value)}>
              <option value="score">Sort by Score</option>
              <option value="name">Sort by Name</option>
            </select>
          </div>

          <div className="sort-box">
            <select value={decisionFilter} onChange={(event) => setDecisionFilter(event.target.value)}>
              <option value="ALL">All Decisions</option>
              <option value="SHORTLIST">Shortlist</option>
              <option value="REVIEW">Review</option>
              <option value="REJECT">Reject</option>
            </select>
          </div>
        </div>
      </div>

      <ResultsGrid results={processedData} />
    </div>
  );
};

export default Analytics;
