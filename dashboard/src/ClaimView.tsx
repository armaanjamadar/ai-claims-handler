import { useEffect, useState } from "react";
import { fetchClaim } from "./api";
import { ClaimOverview, CustomerPanel, PolicyPanel } from "./ClaimSections";
import { DecisionPanel } from "./DecisionPanel";
import { StatusBadge } from "./StatusBadge";
import { StepsPanel } from "./StepsPanel";
import type { ClaimDetail } from "./types";

const POLL_INTERVAL_MS = 2000;

interface ClaimViewProps {
  readonly claimId: string;
  readonly onBack: () => void;
}

export function ClaimView({ claimId, onBack }: ClaimViewProps) {
  const [claim, setClaim] = useState<ClaimDetail | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    const load = () => {
      fetchClaim(claimId)
        .then((body) => {
          if (active) {
            setClaim(body);
            setError(null);
          }
        })
        .catch((reason: unknown) => {
          if (active) setError(String(reason));
        });
    };
    load();
    const timer = setInterval(load, POLL_INTERVAL_MS);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [claimId]);

  if (error && !claim) {
    return (
      <p className="error">
        Could not load claim {claimId}: {error}
      </p>
    );
  }
  if (!claim) return <p>Loading claim {claimId}...</p>;

  return (
    <>
      <div className="claim-heading">
        <button type="button" className="back-button" onClick={onBack}>
          Back to queue
        </button>
        <h2>{claim.claim_id}</h2>
        <StatusBadge status={claim.status} />
      </div>
      <p className="summary">{claim.summary}</p>
      {error && <p className="error">{error}</p>}
      <div className="claim-grid">
        <div className="claim-main">
          <ClaimOverview claim={claim} />
        </div>
        <div className="claim-side">
          <DecisionPanel
            claim={claim}
            onSignedOff={(updated) => {
              setClaim(updated);
            }}
          />
          <StepsPanel steps={claim.steps} />
        </div>
      </div>
      <div className="claim-grid">
        <PolicyPanel claim={claim} />
        <CustomerPanel claim={claim} />
      </div>
    </>
  );
}
