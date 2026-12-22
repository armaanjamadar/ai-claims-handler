import { formatDateTime } from "./format";
import type { ClaimStep } from "./types";

export function StepsPanel({ steps }: { readonly steps: ClaimStep[] }) {
  return (
    <section className="panel">
      <h3>What the agent is doing</h3>
      {steps.length === 0 ? (
        <p className="muted">No steps recorded yet.</p>
      ) : (
        <ol className="steps">
          {steps.map((step, index) => (
            <li key={`${step.created_at}-${String(index)}`}>
              <span>{step.text}</span>
              <time className="muted">{formatDateTime(step.created_at)}</time>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
