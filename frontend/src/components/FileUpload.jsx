import React, { useRef } from 'react';
import { UploadCloud } from 'lucide-react';
import './FileUpload.css';

const FileUpload = ({ files, setFiles }) => {
  const fileInputRef = useRef(null);

  const handleFileChange = (e) => {
    if (e.target.files) {
      setFiles(Array.from(e.target.files));
    }
  };

  const handleDragOver = (e) => {
    e.preventDefault();
  };

  const handleDrop = (e) => {
    e.preventDefault();
    if (e.dataTransfer.files) {
      setFiles(Array.from(e.dataTransfer.files));
    }
  };

  return (
    <div 
      className="drop-zone" 
      onDragOver={handleDragOver} 
      onDrop={handleDrop}
      onClick={() => fileInputRef.current.click()}
    >
      <UploadCloud size={48} className="drop-icon" />
      {files.length > 0 ? (
        <div className="file-list">
          <p className="file-count">{files.length} file(s) selected</p>
          <ul className="file-names">
            {files.map((file, idx) => (
              <li key={idx}>{file.name}</li>
            ))}
          </ul>
        </div>
      ) : (
        <p>Drag files here or <span>browse</span></p>
      )}
      <input 
        type="file" 
        multiple 
        hidden 
        ref={fileInputRef} 
        onChange={handleFileChange} 
        accept=".pdf,.docx,.txt"
      />
    </div>
  );
};

export default FileUpload;
