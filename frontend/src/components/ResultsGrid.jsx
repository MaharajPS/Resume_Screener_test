import React from 'react';
import { Download, Loader2 } from 'lucide-react';
import CandidateCard from './CandidateCard';
import { exportCandidatesToExcel } from '../utils/exportExcel';
import './ResultsGrid.css';

const ResultsGrid = ({ results = [], loading = false }) => {
  if (loading) {
    return (
      <div className="results-loading glass-card">
        <Loader2 className="loading-spinner" size={26} />
        <span>Analyzing resumes and preparing candidate insights...</span>
      </div>
    );
  }

  return (
    <section className="results-panel">
      <div className="results-panel__header">
        <div>
          <p className="candidate-count">{results.length} candidates analyzed</p>
          <h3>Ranked Candidate Cards</h3>
        </div>

        <button
          className="export-button"
          type="button"
          onClick={() => exportCandidatesToExcel(results)}
          disabled={!results.length}
        >
          <Download size={17} />
          Export Excel
        </button>
      </div>

      {results.length ? (
        <div className="results-grid">
          {results.map((candidate, index) => (
            <CandidateCard
              key={candidate.id || `${candidate.name}-${index}`}
              candidate={candidate}
              rank={index}
            />
          ))}
        </div>
      ) : (
        <div className="empty-results glass-card">
          <h3>No Candidates Found</h3>
          <p>Run an analysis or adjust your search filters to see candidate cards here.</p>
        </div>
      )}
    </section>
  );
};

export default ResultsGrid;
