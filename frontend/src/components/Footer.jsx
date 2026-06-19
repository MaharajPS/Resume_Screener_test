import React from 'react';
import './Footer.css';

const Footer = () => {
  return (
    <footer className="footer glass-card">
      <div className="container footer-content">
        <div className="footer-logo">
          <span className="gradient-text">HireMind AI</span>
          <p>Intelligent AI Resume Analyzer</p>
        </div>
        <div className="footer-links">
          <a href="#">Privacy Policy</a>
          <a href="#">Terms of Service</a>
          <a href="#">Contact Support</a>
        </div>
      </div>
      <div className="footer-bottom">
        <p>&copy; {new Date().getFullYear()} HireMind AI. All rights reserved.</p>
      </div>
    </footer>
  );
};

export default Footer;
