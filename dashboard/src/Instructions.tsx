import { useEffect, useState } from "react";
import { fetchInstructions } from "./api";

export function Instructions() {
  const [text, setText] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    fetchInstructions()
      .then((body) => {
        if (active) setText(body);
      })
      .catch((reason: unknown) => {
        if (active) setError(String(reason));
      });
    return () => {
      active = false;
    };
  }, []);

  if (error) {
    return <p className="error">Could not load the instructions: {error}</p>;
  }
  if (text === null) return <p>Loading the agent instructions...</p>;

  return (
    <section className="panel">
      <h2>Agent instructions</h2>
      <p className="muted">
        Read only. These are the instructions the agent works from.
      </p>
      <div className="instructions">{text}</div>
    </section>
  );
}
