import { formatDateTime, formatLabel, formatMoney } from "./format";
import { SignOffButton } from "./SignOffButton";
import type { ClaimDetail } from "./types";

interface DecisionPanelProps {
  readonly claim: ClaimDetail;
  readonly onSignedOff: (claim: ClaimDetail) => void;
}

export function DecisionPanel({ claim, onSignedOff }: DecisionPanelProps) {
  const { decision, payment } = claim;

  let paymentStatus: string;
  if (payment) {
    paymentStatus = `Paid ${formatMoney(payment.amount)} on ${formatDateTime(payment.paid_at)}`;
  } else if (claim.status === "waiting_for_signoff") {
    paymentStatus = "Payment pending: waiting for a handler's sign-off";
  } else if (decision?.decision === "approve") {
    paymentStatus = "Payment not yet recorded";
  } else {
    paymentStatus = "No payment";
  }

  return (
    <section className="panel">
      <h3>Decision</h3>
      {!decision ? (
        <p className="muted">No decision yet.</p>
      ) : (
        <>
          <p className="decision-line">
            <span className={`decision decision-${decision.decision}`}>
              {formatLabel(decision.decision)}
            </span>
            <span className="payout">{formatMoney(decision.payout)}</span>
          </p>
          <dl className="facts">
            <dt>Calculation</dt>
            <dd>{decision.calculation}</dd>
            <dt>Reason</dt>
            <dd>{decision.reason}</dd>
            <dt>Policy section</dt>
            <dd>{decision.policy_section}</dd>
            <dt>Decided</dt>
            <dd>{formatDateTime(decision.decided_at)}</dd>
          </dl>
        </>
      )}
      <p className="payment-status">{paymentStatus}</p>
      {claim.status === "waiting_for_signoff" && decision && (
        <SignOffButton
          claimId={claim.claim_id}
          payout={decision.payout}
          onSignedOff={onSignedOff}
        />
      )}
    </section>
  );
}
