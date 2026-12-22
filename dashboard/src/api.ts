import type { ClaimDetail, ClaimSummary } from "./types";

async function readJson<T>(response: Response): Promise<T> {
  if (!response.ok) {
    throw new Error(`Request failed with status ${String(response.status)}`);
  }
  return (await response.json()) as T;
}

export async function fetchClaims(): Promise<ClaimSummary[]> {
  return readJson<ClaimSummary[]>(await fetch("/api/claims"));
}

export async function fetchClaim(claimId: string): Promise<ClaimDetail> {
  return readJson<ClaimDetail>(
    await fetch(`/api/claims/${encodeURIComponent(claimId)}`),
  );
}

export async function fetchInstructions(): Promise<string> {
  const body = await readJson<{ text: string }>(
    await fetch("/api/instructions"),
  );
  return body.text;
}
