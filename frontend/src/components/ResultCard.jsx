export default function ResultCard({ data }) {
  return (
    <div className="card">
      <h3>{data.name}</h3>
      <p>Score: {data.final_score}%</p>
      <p>Decision: {data.decision}</p>
    </div>
  );
}