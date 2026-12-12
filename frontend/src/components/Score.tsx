// The pieces of a ranking card: the score ring, a bar per indicator, and an importance pill.

/** Green from 80, orange from 50, red below. The number is always shown beside it. */
const shade = (score: number) => (score >= 80 ? "var(--good)" : score >= 50 ? "var(--fair)" : "var(--poor)");

/** The total score out of 100, as a ring filled to that share, with the number inside. */
export function ScoreRing({ score }: { score: number }) {
  return (
    <div
      className="score-ring"
      role="img"
      aria-label={`Score ${Math.round(score)} out of 100`}
      style={{ background: `conic-gradient(var(--accent) ${score}%, var(--track) 0)` }}
    >
      <span>{Math.round(score)}</span>
    </div>
  );
}

/** One indicator's score from 0 to 100. null: no data, so the track stays empty. */
export function ScoreBar({ score }: { score: number | null }) {
  return (
    <div className="track" aria-hidden="true">
      {score !== null && <i style={{ width: `${Math.max(score, 2)}%`, background: shade(score) }} />}
    </div>
  );
}

/** An indicator the user chose: five dots set its importance, × removes it. */
export function ImportancePill(props: {
  label: string;
  value: number;
  note?: string; // such as "no data in 2024"
  onChange: (value: number) => void;
  onRemove: () => void;
}) {
  return (
    <span className={props.note ? "pill importance off" : "pill importance"} title={props.note}>
      {props.label}
      <span className="dots" role="group" aria-label={`Importance of ${props.label}`}>
        {[1, 2, 3, 4, 5].map((level) => (
          <button
            key={level}
            type="button"
            className={level <= props.value ? "dot on" : "dot"}
            aria-label={`Importance ${level} of 5`}
            aria-pressed={level === props.value}
            onClick={() => props.onChange(level)}
          />
        ))}
      </span>
      <button type="button" className="remove" aria-label={`Remove ${props.label}`} onClick={props.onRemove}>
        ×
      </button>
    </span>
  );
}
