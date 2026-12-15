const LEVEL_COLOR = { strong: "var(--good)", good: "var(--ok)", partial: "var(--warn)", low: "var(--bad)" };

export default function ScoreRing({ score, level, size = 168 }) {
  const stroke = size * 0.085;
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  const offset = c * (1 - Math.max(0, Math.min(100, score)) / 100);
  return (
    <svg className="score-ring" width={size} height={size} viewBox={`0 0 ${size} ${size}`} role="img" aria-label={`${score}/100`}>
      <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="var(--track)" strokeWidth={stroke} />
      <circle
        cx={size / 2} cy={size / 2} r={r} fill="none" stroke={LEVEL_COLOR[level]} strokeWidth={stroke}
        strokeLinecap="round" strokeDasharray={c} strokeDashoffset={offset}
        transform={`rotate(-90 ${size / 2} ${size / 2})`} style={{ transition: "stroke-dashoffset 900ms ease" }}
      />
      <text x="50%" y="50%" textAnchor="middle" dominantBaseline="central" className="score-ring-value" style={{ fontSize: size * 0.3 }}>
        {Math.round(score)}
      </text>
    </svg>
  );
}

export function ScorePill({ score }) {
  const level = score >= 75 ? "strong" : score >= 55 ? "good" : score >= 35 ? "partial" : "low";
  return <span className={`score-pill ${level}`}>{Math.round(score)}</span>;
}
