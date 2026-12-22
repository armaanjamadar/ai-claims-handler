import { useEffect, useState } from "react";
import { fetchClaims } from "./api";
import { formatDate, formatLabel, formatMoney } from "./format";
import { StatusBadge } from "./StatusBadge";
import type { ClaimSummary } from "./types";

interface QueueProps {
  readonly onOpenClaim: (claimId: string) => void;
}

export function Queue({ onOpenClaim }: QueueProps) {
  const [claims, setClaims] = useState<ClaimSummary[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    fetchClaims()
      .then((body) => {
        if (active) setClaims(body);
      })
      .catch((reason: unknown) => {
        if (active) setError(String(reason));
      });
    return () => {
      active = false;
    };
  }, []);

  if (error) return <p className="error">Could not load the queue: {error}</p>;
  if (!claims) return <p>Loading the claims queue...</p>;

  return (
    <section className="panel">
      <h2>Claims queue</h2>
      <p className="muted">{claims.length} claims</p>
      <table className="queue-table">
        <thead>
          <tr>
            <th>Claim</th>
            <th>Customer</th>
            <th>Type</th>
            <th>Submitted</th>
            <th>Claimed</th>
            <th>State</th>
            <th>Decision</th>
            <th>Payout</th>
          </tr>
        </thead>
        <tbody>
          {claims.map((claim) => (
            <tr key={claim.claim_id}>
              <td>
                <button
                  type="button"
                  className="claim-link"
                  onClick={() => {
                    onOpenClaim(claim.claim_id);
                  }}
                >
                  {claim.claim_id}
                </button>
              </td>
              <td>{claim.customer_name}</td>
              <td>{formatLabel(claim.claim_type)}</td>
              <td>{formatDate(claim.submitted_on)}</td>
              <td className="money">{formatMoney(claim.amount_claimed)}</td>
              <td>
                <StatusBadge status={claim.status} />
              </td>
              <td>
                {claim.decision ? (
                  <span className={`decision decision-${claim.decision}`}>
                    {formatLabel(claim.decision)}
                  </span>
                ) : (
                  "—"
                )}
              </td>
              <td className="money">
                {claim.payout === null ? "—" : formatMoney(claim.payout)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
