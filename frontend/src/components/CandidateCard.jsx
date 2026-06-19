import React, { useMemo, useState } from 'react';
import { ChevronDown, ChevronUp, CheckCircle2, CircleAlert, FileText, XCircle } from 'lucide-react';
import './CandidateCard.css';

const decisionConfig = {
  SHORTLIST: {
    className: 'decision-pill decision-shortlist',
    icon: CheckCircle2,
  },
  REVIEW: {
    className: 'decision-pill decision-review',
    icon: CircleAlert,
  },
  REJECT: {
    className: 'decision-pill decision-reject',
    icon: XCircle,
  },
};

const asList = (value) => {
  if (Array.isArray(value)) return value.filter(Boolean);
  if (!value) return [];
  return String(value)
    .split(/\n|,|;|-/)
    .map((item) => item.trim())
    .filter(Boolean);
};

const getScore = (candidate) => {
  const score = candidate.score ?? candidate.final_score ?? candidate.overall ?? 0;
  return Math.round(Number(score) || 0);
};

const getMetric = (candidate, key) => {
  const value = Number(candidate[key] ?? 0);
  return Number.isFinite(value) ? Math.round(value) : 0;
};

const CandidateCard = ({ candidate, rank }) => {
  const [expanded, setExpanded] = useState(rank <= 1);
  const [skillsOpen, setSkillsOpen] = useState(false);
  const score = getScore(candidate);
  const scoringMetrics = [
    { label: 'BM25', value: getMetric(candidate, 'bm25_score') },
    { label: 'FAISS', value: getMetric(candidate, 'faiss_score') },
    { label: 'Keyword', value: getMetric(candidate, 'keyword_score') },
    { label: 'LLM', value: getMetric(candidate, 'llm_score') },
  ];
  const matchedSkills = asList(candidate.matched_skills);
  const strengths = asList(candidate.strengths);
  const weaknesses = asList(candidate.weaknesses);
  const decision = candidate.decision || 'REVIEW';
  const DecisionIcon = decisionConfig[decision]?.icon || CircleAlert;

  const summary = useMemo(() => {
    return candidate.llm_summary || candidate.ranking_explanation || 'No AI summary was returned for this candidate.';
  }, [candidate.llm_summary, candidate.ranking_explanation]);

  return (
    <article className="candidate-card" style={{ animationDelay: `${Math.min(rank, 8) * 70}ms` }}>
      <div className="candidate-card__topline">
        <div className="candidate-card__identity">
          {rank === 0 && <span className="top-match-pill">Top Match</span>}
          <h3 title={candidate.name}>{candidate.name}</h3>
        </div>

        <span className={decisionConfig[decision]?.className || decisionConfig.REVIEW.className}>
          <DecisionIcon size={14} />
          {decision}
        </span>
      </div>

      <div className="candidate-card__score-row">
        <div>
          <p className="candidate-card__eyebrow">Match Score</p>
          <strong className="candidate-card__score gradient-text">{score}%</strong>
        </div>
        <div className="score-ring" aria-label={`Score ${score} percent`}>
          <span>{score}</span>
        </div>
      </div>

      <div className="score-track">
        <span style={{ width: `${Math.min(score, 100)}%` }} />
      </div>

      <section className="score-breakdown" aria-label="Scoring breakdown">
        {scoringMetrics.map((metric) => (
          <div className="score-breakdown__item" key={`${candidate.id || candidate.name}-${metric.label}`}>
            <div className="score-breakdown__top">
              <span>{metric.label}</span>
              <strong>{metric.value}%</strong>
            </div>
            <div className="score-breakdown__track">
              <span style={{ width: `${Math.min(metric.value, 100)}%` }} />
            </div>
          </div>
        ))}
      </section>

      <section className="candidate-card__section skills-dropdown">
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

        {skillsOpen && (
          <div className="tag-wrap skills-dropdown__panel">
            {matchedSkills.length ? matchedSkills.map((skill) => (
              <span className="skill-tag skill-tag--match" key={`match-${candidate.id || candidate.name}-${skill}`}>
                {skill}
              </span>
            )) : <span className="empty-copy">No strong skill matches found.</span>}
          </div>
        )}
      </section>

      <button className="details-toggle" type="button" onClick={() => setExpanded((value) => !value)}>
        <FileText size={16} />
        {expanded ? 'Hide AI insights' : 'View AI insights'}
        {expanded ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
      </button>

      {expanded && (
        <section className="candidate-card__details">
          <div className="summary-scroll">
            <p>{summary}</p>
          </div>

          <div className="insight-grid">
            <div>
              <h4>Strengths</h4>
              <ul>
                {(strengths.length ? strengths : matchedSkills.slice(0, 4)).map((item) => (
                  <li key={`strength-${candidate.id || candidate.name}-${item}`}>{item}</li>
                ))}
              </ul>
            </div>
            <div>
              <h4>Weaknesses</h4>
              <ul>
                {(weaknesses.length ? weaknesses : ['No major concerns were highlighted in the AI summary.']).map((item) => (
                  <li key={`weakness-${candidate.id || candidate.name}-${item}`}>{item}</li>
                ))}
              </ul>
            </div>
          </div>
        </section>
      )}
    </article>
  );
};

export default CandidateCard;
