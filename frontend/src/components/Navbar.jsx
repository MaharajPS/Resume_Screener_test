import React from 'react';
import { NavLink } from 'react-router-dom';
import { Bot } from 'lucide-react';
import './Navbar.css';

const Navbar = () => {
  return (
    <nav className="navbar glass-card">
      <div className="container nav-container">
        <NavLink to="/" className="nav-logo">
          <Bot className="logo-icon" size={28} />
          <span className="gradient-text">HireMind AI</span>
        </NavLink>
        
        <div className="nav-links">
          <NavLink to="/" className={({ isActive }) => isActive ? "nav-link active" : "nav-link"}>Home</NavLink>
          <NavLink to="/analytics" className={({ isActive }) => isActive ? "nav-link active" : "nav-link"}>Analytics</NavLink>
          <a href="#architecture" className="nav-link">Architecture</a>
          <a href="#contact" className="nav-link">Contact</a>
        </div>
      </div>
    </nav>
  );
};

export default Navbar;
