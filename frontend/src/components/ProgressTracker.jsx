import React from 'react';
import { FileText, Search, Database, BrainCircuit } from 'lucide-react';
import './ProgressTracker.css';

const ProgressTracker = ({ step }) => {
  return (
    <div className="analysis-overlay glass-card">
      <h4>Analyzing Resumes...</h4>
      <div className="progress-steps">
        <div className={`step ${step >= 1 ? 'active' : ''}`}>
          <FileText size={18} /> <span>Extracting Text</span>
        </div>
        <div className={`step-line ${step >= 1 ? 'active' : ''}`}></div>
        
        <div className={`step ${step >= 2 ? 'active' : ''}`}>
          <Search size={18} /> <span>BM25 Ranking</span>
        </div>
        <div className={`step-line ${step >= 2 ? 'active' : ''}`}></div>
        
        <div className={`step ${step >= 3 ? 'active' : ''}`}>
          <Database size={18} /> <span>FAISS Matching</span>
        </div>
        <div className={`step-line ${step >= 3 ? 'active' : ''}`}></div>
        
        <div className={`step ${step >= 4 ? 'active' : ''}`}>
          <BrainCircuit size={18} /> <span>Gemini AI</span>
        </div>
      </div>
    </div>
  );
};

export default ProgressTracker;
