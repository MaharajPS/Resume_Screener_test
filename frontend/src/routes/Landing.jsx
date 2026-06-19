import React, { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { FileText, Activity, Sparkles, CheckCircle2, Star, BriefcaseBusiness, GraduationCap, ClipboardList } from 'lucide-react';
import axios from 'axios';
import FileUpload from '../components/FileUpload';
import ProgressTracker from '../components/ProgressTracker';
import './Landing.css';

gsap.registerPlugin(ScrollTrigger);

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:5000';

const JD_FIELD_CONFIG = [
  {
    key: 'must_have_skills',
    label: 'Must-have skills',
    icon: CheckCircle2,
    placeholder: 'Python, FastAPI, SQL, REST APIs',
  },
  {
    key: 'preferred_skills',
    label: 'Preferred but optional',
    icon: Star,
    placeholder: 'Docker, Kubernetes, AWS',
  },
  {
    key: 'roles_responsibilities',
    label: 'Roles and responsibilities',
    icon: ClipboardList,
    placeholder: 'Build backend APIs\nDebug server-side logic\nAutomate scripts',
  },
  {
    key: 'experience',
    label: 'Experience',
    icon: BriefcaseBusiness,
    placeholder: '1-3 years backend development\nInternship experience accepted',
  },
  {
    key: 'qualifications',
    label: 'Qualifications',
    icon: GraduationCap,
    placeholder: 'BSc Computer Science\nRelevant engineering degree',
  },
];

const createEmptyJdProfile = () => JD_FIELD_CONFIG.reduce((acc, field) => {
  acc[field.key] = '';
  return acc;
}, {});

const Landing = () => {
  const navigate = useNavigate();
  const heroRef = useRef(null);
  const uploadRef = useRef(null);

  const [jobDescription, setJobDescription] = useState("");
  const [jdProfile, setJdProfile] = useState(createEmptyJdProfile);
  const [files, setFiles] = useState([]);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysisStep, setAnalysisStep] = useState(0);

  useEffect(() => {
    gsap.fromTo(heroRef.current.children, 
      { y: 50, opacity: 0 }, 
      { y: 0, opacity: 1, duration: 1, stagger: 0.2, ease: "power3.out" }
    );

    gsap.fromTo(uploadRef.current,
      { y: 100, opacity: 0 },
      {
        y: 0, opacity: 1, duration: 1,
        scrollTrigger: {
          trigger: uploadRef.current,
          start: "top 80%",
        }
      }
    );
  }, []);

  const handleAnalyze = async () => {
    const hasStructuredJd = Object.values(jdProfile).some((value) => value.trim());
    if ((!jobDescription.trim() && !hasStructuredJd) || files.length === 0) {
      alert("Please provide JD details and at least one resume file.");
      return;
    }

    setIsAnalyzing(true);
    let step = 1;
    setAnalysisStep(step);
    
    // Simulate progression for visual feedback while parsing
    const interval = setInterval(() => {
      step = step < 3 ? step + 1 : 3;
      setAnalysisStep(step);
    }, 2000);

    try {
      const formData = new FormData();
      formData.append('job_description', jobDescription); // matches FastAPI Form param name
      Object.entries(jdProfile).forEach(([key, value]) => {
        formData.append(key, value);
      });
      files.forEach(file => formData.append('resumes', file)); // matches FastAPI File param name

      const response = await axios.post(`${API_BASE_URL}/api/analyze`, formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        }
      });
      
      clearInterval(interval);
      setAnalysisStep(4);

      setTimeout(() => {
        setIsAnalyzing(false);
        setAnalysisStep(0);
        if (response.data && response.data.results) {
          navigate('/analytics', { state: { results: response.data.results } });
        } else {
          alert('Analysis failed: Server returned malformed response.');
        }
      }, 1500);
    } catch (error) {
      clearInterval(interval);
      setIsAnalyzing(false);
      setAnalysisStep(0);
      console.error(error);
      alert(`Analysis failed: ${error?.response?.data?.detail || error.message}`);
    }
  };

  return (
    <div className="landing-page">
      <section className="hero container" ref={heroRef}>
        <div className="badge glass-card glowing-border">
          <Sparkles size={16} className="text-purple" />
          <span>Powered by HireMind AI</span>
        </div>
        <h1 className="hero-title">
          <span className="gradient-text">Intelligent Resume Analyzer</span>
        </h1>
        <p className="hero-subtitle">
          Revolutionize your hiring process with modern AI-driven insights, deep semantic search, and structural analysis.
        </p>
        
        <div className="hero-stats glass-card">
          <div className="stat">
            <h3 className="gradient-text">99.2%</h3>
            <p>Accuracy</p>
          </div>
          <div className="stat divider"></div>
          <div className="stat">
            <h3 className="gradient-text">10x</h3>
            <p>Faster Screening</p>
          </div>
          <div className="stat divider"></div>
          <div className="stat">
            <Activity className="stat-icon" />
            <p>HireMind AI</p>
          </div>
        </div>

        <div className="hero-actions">
          <button className="btn-primary" onClick={() => document.getElementById('upload-section').scrollIntoView({behavior: 'smooth'})}>Try Demo</button>
        </div>
      </section>

      <section id="upload-section" className="upload-section container" ref={uploadRef}>
        <div className="section-header flex-center" style={{flexDirection: 'column', marginBottom: '48px'}}>
          <h2 className="section-title">Analyze Candidates</h2>
          <p className="text-secondary text-center" style={{maxWidth: '600px'}}>Upload a job description and compare it automatically across hundreds of candidate resumes simultaneously using powerful AI vectors.</p>
        </div>
        
        <div className="upload-grid">
          <div className="upload-card glass-card jd-builder-card">
            <h3><FileText size={20} className="inline-icon"/> Job Description</h3>
            <p className="card-desc">Fill the structured fields for best accuracy. The free-text JD is optional context.</p>
            <div className="jd-structured-grid">
              {JD_FIELD_CONFIG.map(({ key, label, icon: Icon, placeholder }) => (
                <label className="jd-field" key={key}>
                  <span>
                    <Icon size={15} />
                    {label}
                  </span>
                  <textarea
                    placeholder={placeholder}
                    value={jdProfile[key]}
                    onChange={(event) => setJdProfile((current) => ({
                      ...current,
                      [key]: event.target.value,
                    }))}
                  />
                </label>
              ))}
            </div>
            <p className="optional-label">Optional full JD context</p>
            <textarea 
              className="full-jd-textarea"
              placeholder="Paste the complete JD here if you have one. Structured fields above will be used first."
              value={jobDescription}
              onChange={(e) => setJobDescription(e.target.value)}
            ></textarea>
          </div>

          <div className="upload-card glass-card relative-container">
            <h3><Activity size={20} className="inline-icon"/> Upload Resumes</h3>
            <p className="card-desc">Drag & drop candidate resumes (Multiple formats supported).</p>
            
            <FileUpload files={files} setFiles={setFiles} />

            {isAnalyzing && <ProgressTracker step={analysisStep} />}

            {!isAnalyzing && (
              <button className="btn-primary analyze-btn gradient-hover" onClick={handleAnalyze}>
                Analyze Now
              </button>
            )}
          </div>
        </div>
      </section>
    </div>
  );
};

export default Landing;
