import type { ClaimDetail, ClaimSummary } from "./types";

async function readJson<T>(response: Response): Promise<T> {
  if (!response.ok) {
    throw new Error(`Request failed with status ${String(response.status)}`);
  }
  return (await response.json()) as T;
}

async function postJson<T>(url: string, body?: unknown): Promise<T> {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: body === undefined ? "{}" : JSON.stringify(body),
  });
  return readJson<T>(response);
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

export async function signOffClaim(claimId: string): Promise<ClaimDetail> {
  return postJson<ClaimDetail>(
    `/api/claims/${encodeURIComponent(claimId)}/sign-off`,
  );
}

export async function payClaim(
  claimId: string,
  amount: number,
): Promise<{ amount: number; paid_at: string }> {
  return postJson<{ amount: number; paid_at: string }>(
    `/api/claims/${encodeURIComponent(claimId)}/pay`,
    { amount },
  );
}
