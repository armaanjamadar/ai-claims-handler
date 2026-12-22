import { useState } from "react";
import { ClaimView } from "./ClaimView";
import { Instructions } from "./Instructions";
import { Queue } from "./Queue";

type View =
  | { kind: "queue" }
  | { kind: "claim"; claimId: string }
  | { kind: "instructions" };

export function App() {
  const [view, setView] = useState<View>({ kind: "queue" });

  return (
    <div className="app">
      <header className="topbar">
        <div>
          <p className="brand">UnderCover</p>
          <p className="tagline">Travel claims desk</p>
        </div>
        <nav className="nav">
          <button
            type="button"
            className={view.kind !== "instructions" ? "nav-active" : ""}
            aria-current={view.kind !== "instructions" ? "page" : undefined}
            onClick={() => {
              setView({ kind: "queue" });
            }}
          >
            Claims
          </button>
          <button
            type="button"
            className={view.kind === "instructions" ? "nav-active" : ""}
            aria-current={view.kind === "instructions" ? "page" : undefined}
            onClick={() => {
              setView({ kind: "instructions" });
            }}
          >
            Agent instructions
          </button>
        </nav>
      </header>
      <main>
        {view.kind === "queue" && (
          <Queue
            onOpenClaim={(claimId) => {
              setView({ kind: "claim", claimId });
            }}
          />
        )}
        {view.kind === "claim" && (
          <ClaimView
            claimId={view.claimId}
            onBack={() => {
              setView({ kind: "queue" });
            }}
          />
        )}
        {view.kind === "instructions" && <Instructions />}
      </main>
    </div>
  );
}
