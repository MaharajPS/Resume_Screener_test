export default function ResultsSection({ results }) {
  return (
    <div className="results">
      {results.map((r,i)=>(
        <div key={i} className="card">
          <h3>{r.name}</h3>
          <p>Score: {r.final_score}%</p>
          <p>Decision: {r.decision}</p>
        </div>
      ))}
    </div>
  );
}