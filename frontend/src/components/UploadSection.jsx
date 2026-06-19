import { useState } from "react";
import { analyzeResumes } from "../services/api";

export default function UploadSection({ setResults }) {
  const [jd, setJd] = useState("");
  const [files, setFiles] = useState([]);

  const handleSubmit = async () => {
    const data = await analyzeResumes(jd, files);
    setResults(data.results);
  };

  return (
    <div className="upload">
      <textarea
        placeholder="Paste Job Description"
        onChange={e => setJd(e.target.value)}
      />
      <input
        type="file"
        multiple
        onChange={e => setFiles([...e.target.files])}
      />
      <button onClick={handleSubmit}>Analyze</button>
    </div>
  );
}