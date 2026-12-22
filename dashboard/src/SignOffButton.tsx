import { useState } from "react";
import { fetchClaim, payClaim, signOffClaim } from "./api";
import type { ClaimDetail } from "./types";

interface SignOffButtonProps {
  readonly claimId: string;
  readonly payout: number;
  readonly onSignedOff: (claim: ClaimDetail) => void;
}

export function SignOffButton({
  claimId,
  payout,
  onSignedOff,
}: SignOffButtonProps) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const signOff = async () => {
    setBusy(true);
    setError(null);
    try {
      await signOffClaim(claimId);
      await payClaim(claimId, payout);
      onSignedOff(await fetchClaim(claimId));
    } catch (reason: unknown) {
      setError(String(reason));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="signoff">
      <button
        type="button"
        className="signoff-button"
        disabled={busy}
        onClick={() => {
          void signOff();
        }}
      >
        {busy ? "Signing off..." : "Sign off"}
      </button>
      {error && <p className="error">{error}</p>}
    </div>
  );
}
