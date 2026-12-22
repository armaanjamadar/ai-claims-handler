import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
} from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { App } from "./App";
import type { ClaimDetail, ClaimSummary } from "./types";

const summary: ClaimSummary = {
  claim_id: "CLM-1001",
  customer_name: "Maya Patel",
  claim_type: "trip_delay",
  submitted_on: "2026-06-24",
  amount_claimed: 420,
  decision: "approve",
  payout: 1250,
  status: "waiting_for_signoff",
};

const claim: ClaimDetail = {
  claim_id: "CLM-1001",
  policy_id: "POL-2001",
  customer_id: "CUS-3001",
  claim_type: "trip_delay",
  submitted_on: "2026-06-24",
  incident_date: "2026-06-18",
  incident_location: "Rome, Italy",
  summary: "Flight home canceled by the airline, rebooked the next morning",
  story: "My flight home from Rome was canceled because of a crew problem.",
  items: [
    {
      description: "Airport hotel, one night",
      category: "accommodation",
      amount: 245,
    },
  ],
  amount_claimed: 420,
  documents: [
    {
      name: "Meridian Air cancellation notice",
      type: "carrier_report",
      content: "Flight MA 611 was canceled because of crew availability.",
    },
  ],
  status: "waiting_for_signoff",
  customer_name: "Maya Patel",
  policy: {
    policy_id: "POL-2001",
    customer_id: "CUS-3001",
    plan: "premium",
    add_ons: ["adventure_sports"],
    purchased_on: "2026-04-22",
    sold_through: "Meridian Air checkout",
    trip: {
      destination: "Rome, Italy",
      departs_on: "2026-06-10",
      returns_on: "2026-06-18",
      trip_cost: 3100,
    },
    travelers: ["Maya Patel"],
    status: "active",
  },
  plan: {
    plan: "premium",
    name: "UnderCover Premium",
    trip_cancellation_max: 5000,
    trip_delay_waiting_hours: 6,
    trip_delay_max: 800,
    baggage_delay_waiting_hours: 12,
    baggage_delay_max: 300,
    baggage_max: 1500,
    per_item_limit: 300,
    passport_max: 250,
    emergency_medical_max: 100000,
    deductible: 50,
  },
  customer: {
    customer_id: "CUS-3001",
    name: "Maya Patel",
    email: "maya.patel@example.com",
    phone: "+1 201 555 0143",
    date_of_birth: "1988-03-14",
    address: {
      street: "48 Wayne Street, Apt 5C",
      city: "Jersey City",
      state: "NJ",
      zip: "07302",
    },
    customer_since: "2023-04-11",
    previous_claims: [
      {
        claim_id: "CLM-0412",
        filed_on: "2024-08-19",
        incident_date: "2024-08-09",
        claim_type: "baggage_delay",
        summary: "Checked bag arrived 30 hours late in Lisbon",
        outcome: "approved",
        amount_paid: 140,
      },
    ],
  },
  decision: {
    decision: "approve",
    payout: 1250,
    calculation: "Hotel 245 + meals 95 = 1250 after limits.",
    reason: "The delay is covered under the wording. Receipts match the claim.",
    policy_section: "Section 3. Trip Delay",
    decided_at: "2026-12-22T10:00:00+00:00",
  },
  payment: null,
  steps: [
    { text: "Read claim CLM-1001", created_at: "2026-12-22T09:59:00+00:00" },
  ],
};

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

function requestUrl(input: RequestInfo | URL): string {
  if (typeof input === "string") return input;
  if (input instanceof URL) return input.href;
  return input.url;
}

function mockApi(
  options: {
    claims?: ClaimSummary[] | Error;
    claim?: ClaimDetail | Error;
    instructions?: string | Error;
  } = {},
) {
  const fetchMock = vi.fn((input: RequestInfo | URL) => {
    const url = requestUrl(input);
    if (url === "/api/claims") {
      const claims = options.claims ?? [summary];
      return claims instanceof Error
        ? Promise.reject(claims)
        : Promise.resolve(jsonResponse(claims));
    }
    if (url === "/api/claims/CLM-1001") {
      const detail = options.claim ?? claim;
      return detail instanceof Error
        ? Promise.reject(detail)
        : Promise.resolve(jsonResponse(detail));
    }
    if (url === "/api/instructions") {
      const text = options.instructions ?? "# UnderCover Agent instructions";
      return text instanceof Error
        ? Promise.reject(text)
        : Promise.resolve(jsonResponse({ text }));
    }
    return Promise.resolve(new Response("not found", { status: 404 }));
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

function signOffApi(
  options: {
    readonly failSignOff?: boolean;
    readonly gate?: Promise<void>;
  } = {},
) {
  const calls: string[] = [];
  let detail: ClaimDetail = claim;
  vi.stubGlobal(
    "fetch",
    vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = requestUrl(input);
      const method = init?.method ?? "GET";
      if (url === "/api/claims") return jsonResponse([summary]);
      if (url === "/api/claims/CLM-1001" && method === "GET") {
        return jsonResponse(detail);
      }
      if (url === "/api/claims/CLM-1001/sign-off") {
        calls.push("sign-off");
        if (options.gate) await options.gate;
        if (options.failSignOff) {
          return new Response(JSON.stringify({ detail: "Sign-off failed" }), {
            status: 409,
            headers: { "Content-Type": "application/json" },
          });
        }
        return jsonResponse(detail);
      }
      if (url === "/api/claims/CLM-1001/pay") {
        const body = init?.body as string;
        calls.push(body);
        const paid_at = "2026-12-22T11:00:00+00:00";
        detail = {
          ...detail,
          status: "decided",
          payment: { amount: 1250, paid_at },
        };
        return jsonResponse({ amount: 1250, paid_at });
      }
      return new Response("not found", { status: 404 });
    }),
  );
  return { calls };
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

it("shows the queue and opens a claim in full", async () => {
  mockApi();
  render(<App />);
  expect(await screen.findByText("CLM-1001")).toBeDefined();
  expect(screen.getByText("Maya Patel")).toBeDefined();
  expect(screen.getByText("Waiting for sign-off")).toBeDefined();
  expect(screen.getByText("24/06/2026")).toBeDefined();
  expect(screen.getByText("$420.00")).toBeDefined();
  expect(screen.getByRole("columnheader", { name: "Decision" })).toBeDefined();
  expect(screen.getByRole("columnheader", { name: "Payout" })).toBeDefined();
  expect(screen.getByText("Approve")).toBeDefined();
  expect(screen.getByText("Approve").className).toBe(
    "decision decision-approve",
  );
  expect(screen.getByText("$1,250.00")).toBeDefined();

  fireEvent.click(screen.getByRole("button", { name: "CLM-1001" }));
  expect(await screen.findByText("Customer's story")).toBeDefined();
  expect(screen.getByText(claim.story)).toBeDefined();
  expect(screen.getByText(/Incident 18\/06\/2026/)).toBeDefined();
  expect(screen.getByText(/10\/06\/2026 to 18\/06\/2026/)).toBeDefined();
  expect(screen.getByText("Meridian Air cancellation notice")).toBeDefined();
  expect(screen.getByText("UnderCover Premium")).toBeDefined();
  expect(screen.getByText("11/04/2023")).toBeDefined();
  expect(screen.getByText("CLM-0412")).toBeDefined();
  expect(screen.getByText(/19\/08\/2024/)).toBeDefined();
  expect(
    screen.getByText("Hotel 245 + meals 95 = 1250 after limits."),
  ).toBeDefined();
  expect(screen.getByText("22/12/2026 10:00:00")).toBeDefined();
  expect(screen.getByText("Section 3. Trip Delay")).toBeDefined();
  expect(screen.getByText("Read claim CLM-1001")).toBeDefined();
  expect(screen.getByText("22/12/2026 09:59:00")).toBeDefined();
  expect(screen.getByText("$1,250.00")).toBeDefined();
  expect(
    screen.getByText("Payment pending: waiting for a handler's sign-off"),
  ).toBeDefined();

  fireEvent.click(screen.getByRole("button", { name: "Back to queue" }));
  expect(await screen.findByText("Claims queue")).toBeDefined();
});

it("shows a dash for a claim with no decision or payout", async () => {
  mockApi({
    claims: [{ ...summary, decision: null, payout: null, status: "waiting" }],
  });
  render(<App />);
  expect(await screen.findByText("CLM-1001")).toBeDefined();
  expect(screen.getAllByText("—")).toHaveLength(2);
});

it("shows the agent instructions read only", async () => {
  mockApi({ instructions: "Work from the policy wording." });
  render(<App />);
  await screen.findByText("Claims queue");
  fireEvent.click(screen.getByRole("button", { name: "Agent instructions" }));
  expect(
    await screen.findByText("Work from the policy wording."),
  ).toBeDefined();
  expect(screen.queryByRole("textbox")).toBeNull();
  expect(screen.queryByRole("button", { name: /save/i })).toBeNull();
});

it("polls an open claim so new steps and decisions appear", async () => {
  const initial = {
    ...claim,
    decision: null,
    status: "in_progress",
    steps: [],
  };
  let claimCalls = 0;
  vi.stubGlobal(
    "fetch",
    vi.fn((input: RequestInfo | URL) => {
      const url = requestUrl(input);
      if (url === "/api/claims")
        return Promise.resolve(jsonResponse([summary]));
      if (url === "/api/claims/CLM-1001") {
        claimCalls += 1;
        return Promise.resolve(
          jsonResponse(claimCalls === 1 ? initial : claim),
        );
      }
      return Promise.resolve(new Response("not found", { status: 404 }));
    }),
  );
  render(<App />);
  fireEvent.click(await screen.findByRole("button", { name: "CLM-1001" }));
  expect(await screen.findByText("No steps recorded yet.")).toBeDefined();
  expect(
    await screen.findByText("Read claim CLM-1001", {}, { timeout: 3500 }),
  ).toBeDefined();
  expect(await screen.findByText("Waiting for sign-off")).toBeDefined();
});

it("shows errors when the API fails", async () => {
  mockApi({ claims: new Error("offline") });
  render(<App />);
  expect(await screen.findByText(/Could not load the queue/)).toBeDefined();
  cleanup();

  mockApi({ claim: new Error("offline") });
  render(<App />);
  fireEvent.click(await screen.findByRole("button", { name: "CLM-1001" }));
  expect(
    await screen.findByText(/Could not load claim CLM-1001/),
  ).toBeDefined();
  cleanup();

  mockApi({ instructions: new Error("offline") });
  render(<App />);
  await screen.findByText("Claims queue");
  fireEvent.click(screen.getByRole("button", { name: "Agent instructions" }));
  expect(
    await screen.findByText(/Could not load the instructions/),
  ).toBeDefined();
});

it("signs off and pays in order, with loading and paid states", async () => {
  let release: () => void = () => undefined;
  const gate = new Promise<void>((resolve) => {
    release = resolve;
  });
  const { calls } = signOffApi({ gate });
  render(<App />);
  fireEvent.click(await screen.findByRole("button", { name: "CLM-1001" }));
  const button = await screen.findByRole("button", { name: "Sign off" });
  expect(
    screen.getByText("Payment pending: waiting for a handler's sign-off"),
  ).toBeDefined();
  fireEvent.click(button);
  const busy = await screen.findByRole("button", { name: "Signing off..." });
  expect((busy as HTMLButtonElement).disabled).toBe(true);
  await act(async () => {
    release();
    await Promise.resolve();
  });
  expect(
    await screen.findByText("Paid $1,250.00 on 22/12/2026 11:00:00"),
  ).toBeDefined();
  expect(screen.getByText("Decided", { selector: ".badge" })).toBeDefined();
  expect(calls).toEqual(["sign-off", '{"amount":1250}']);
  expect(screen.queryByRole("button", { name: "Sign off" })).toBeNull();
});

it("shows an error when sign-off fails and keeps the button", async () => {
  const { calls } = signOffApi({ failSignOff: true });
  render(<App />);
  fireEvent.click(await screen.findByRole("button", { name: "CLM-1001" }));
  fireEvent.click(await screen.findByRole("button", { name: "Sign off" }));
  expect(
    await screen.findByText(/Request failed with status 409/),
  ).toBeDefined();
  expect(calls).toEqual(["sign-off"]);
  expect(screen.getByRole("button", { name: "Sign off" })).toBeDefined();
});

it("hides the sign-off button on a decided claim", async () => {
  const paid = {
    ...claim,
    status: "decided",
    payment: { amount: 1250, paid_at: "2026-12-22T11:00:00+00:00" },
  };
  vi.stubGlobal(
    "fetch",
    vi.fn((input: RequestInfo | URL) => {
      const url = requestUrl(input);
      if (url === "/api/claims")
        return Promise.resolve(jsonResponse([summary]));
      if (url === "/api/claims/CLM-1001") {
        return Promise.resolve(jsonResponse(paid));
      }
      return Promise.resolve(new Response("not found", { status: 404 }));
    }),
  );
  render(<App />);
  fireEvent.click(await screen.findByRole("button", { name: "CLM-1001" }));
  expect(
    await screen.findByText("Paid $1,250.00 on 22/12/2026 11:00:00"),
  ).toBeDefined();
  expect(screen.queryByRole("button", { name: "Sign off" })).toBeNull();
});
