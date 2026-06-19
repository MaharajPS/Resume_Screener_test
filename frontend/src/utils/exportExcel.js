export const exportCandidatesToExcel = async (candidates = []) => {
  if (!candidates.length) return;

  const cleanText = (value) => String(value || '')
    .replace(/\*\*/g, '')
    .replace(/\s*\n+\s*/g, '\n')
    .trim();

  const rows = candidates.map((candidate) => ({
    Name: candidate.name,
    Score: candidate.score ?? candidate.final_score ?? candidate.overall ?? 0,
    'BM25 Score': candidate.bm25_score ?? 0,
    'FAISS Score': candidate.faiss_score ?? 0,
    'Keyword Score': candidate.keyword_score ?? 0,
    'LLM Score': candidate.llm_score ?? 0,
    Decision: candidate.decision,
    'Matched Skills': (candidate.matched_skills || []).join(', '),
    Summary: cleanText(candidate.llm_summary),
    Strengths: (candidate.strengths || []).map(cleanText).join('\n'),
    Weaknesses: (candidate.weaknesses || []).map(cleanText).join('\n'),
  }));

  const XLSX = await import('xlsx');
  const worksheet = XLSX.utils.json_to_sheet(rows);
  worksheet['!cols'] = [
    { wch: 30 },
    { wch: 10 },
    { wch: 12 },
    { wch: 12 },
    { wch: 14 },
    { wch: 12 },
    { wch: 12 },
    { wch: 42 },
    { wch: 72 },
    { wch: 48 },
    { wch: 48 },
  ];

  const range = XLSX.utils.decode_range(worksheet['!ref']);
  for (let row = range.s.r; row <= range.e.r; row += 1) {
    for (let col = range.s.c; col <= range.e.c; col += 1) {
      const cellAddress = XLSX.utils.encode_cell({ r: row, c: col });
      const cell = worksheet[cellAddress];
      if (!cell) continue;
      cell.s = {
        alignment: {
          vertical: 'top',
          wrapText: true,
        },
      };
    }
  }

  const workbook = XLSX.utils.book_new();
  XLSX.utils.book_append_sheet(workbook, worksheet, 'Candidates');
  XLSX.writeFile(workbook, 'resume-screening-results.xlsx');
};
