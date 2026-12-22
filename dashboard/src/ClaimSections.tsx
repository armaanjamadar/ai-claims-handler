import { formatDate, formatLabel, formatMoney } from "./format";
import type { ClaimDetail } from "./types";

export function ClaimOverview({ claim }: { readonly claim: ClaimDetail }) {
  return (
    <>
      <section className="panel">
        <h3>Claim {claim.claim_id}</h3>
        <p className="muted">
          {claim.customer_name} · {formatLabel(claim.claim_type)} · Incident{" "}
          {formatDate(claim.incident_date)} · {claim.incident_location}
        </p>
        <h4>Customer&apos;s story</h4>
        <p>{claim.story}</p>
        <h4>Items claimed</h4>
        <table className="detail-table">
          <thead>
            <tr>
              <th>Description</th>
              <th>Category</th>
              <th>Amount</th>
            </tr>
          </thead>
          <tbody>
            {claim.items.map((item, index) => (
              <tr key={`${item.description}-${String(index)}`}>
                <td>{item.description}</td>
                <td>{formatLabel(item.category)}</td>
                <td className="money">{formatMoney(item.amount)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="total">
          Total claimed:{" "}
          <span className="money">{formatMoney(claim.amount_claimed)}</span>
        </p>
      </section>
      <section className="panel">
        <h3>Documents</h3>
        {claim.documents.length === 0 ? (
          <p className="muted">No documents were provided.</p>
        ) : (
          <ul className="documents">
            {claim.documents.map((document, index) => (
              <li key={`${document.name}-${String(index)}`}>
                <strong>{document.name}</strong>{" "}
                <span className="muted">({formatLabel(document.type)})</span>
                <p>{document.content}</p>
              </li>
            ))}
          </ul>
        )}
      </section>
    </>
  );
}

export function PolicyPanel({ claim }: { readonly claim: ClaimDetail }) {
  const { policy, plan } = claim;
  return (
    <section className="panel">
      <h3>Policy and plan</h3>
      <dl className="facts">
        <dt>Policy</dt>
        <dd>{policy.policy_id}</dd>
        <dt>Plan</dt>
        <dd>{plan.name}</dd>
        <dt>Purchased</dt>
        <dd>{formatDate(policy.purchased_on)}</dd>
        <dt>Trip</dt>
        <dd>
          {policy.trip.destination}, {formatDate(policy.trip.departs_on)} to{" "}
          {formatDate(policy.trip.returns_on)}
        </dd>
        <dt>Trip cost</dt>
        <dd className="money">{formatMoney(policy.trip.trip_cost)}</dd>
        <dt>Travelers</dt>
        <dd>{policy.travelers.join(", ")}</dd>
        <dt>Add-ons</dt>
        <dd>
          {policy.add_ons.length > 0
            ? policy.add_ons.map(formatLabel).join(", ")
            : "None"}
        </dd>
      </dl>
      <h4>Plan limits</h4>
      <table className="detail-table">
        <tbody>
          <tr>
            <th>Trip delay maximum</th>
            <td className="money">{formatMoney(plan.trip_delay_max)}</td>
          </tr>
          <tr>
            <th>Trip delay waiting period</th>
            <td>{plan.trip_delay_waiting_hours} hours</td>
          </tr>
          <tr>
            <th>Baggage and personal effects maximum</th>
            <td className="money">{formatMoney(plan.baggage_max)}</td>
          </tr>
          <tr>
            <th>Per-item limit</th>
            <td className="money">{formatMoney(plan.per_item_limit)}</td>
          </tr>
          <tr>
            <th>Emergency medical maximum</th>
            <td className="money">{formatMoney(plan.emergency_medical_max)}</td>
          </tr>
          <tr>
            <th>Deductible</th>
            <td className="money">{formatMoney(plan.deductible)}</td>
          </tr>
        </tbody>
      </table>
    </section>
  );
}

export function CustomerPanel({ claim }: { readonly claim: ClaimDetail }) {
  const { customer } = claim;
  return (
    <section className="panel">
      <h3>Customer and claim history</h3>
      <dl className="facts">
        <dt>Name</dt>
        <dd>{customer.name}</dd>
        <dt>Email</dt>
        <dd>{customer.email}</dd>
        <dt>Phone</dt>
        <dd>{customer.phone}</dd>
        <dt>Address</dt>
        <dd>
          {customer.address.street}, {customer.address.city},{" "}
          {customer.address.state} {customer.address.zip}
        </dd>
        <dt>Customer since</dt>
        <dd>{formatDate(customer.customer_since)}</dd>
      </dl>
      <h4>Previous claims</h4>
      {customer.previous_claims.length === 0 ? (
        <p className="muted">No previous claims.</p>
      ) : (
        <ul className="history">
          {customer.previous_claims.map((previous) => (
            <li key={previous.claim_id}>
              <strong>{previous.claim_id}</strong> ·{" "}
              {formatDate(previous.filed_on)} ·{" "}
              {formatLabel(previous.claim_type)} ·{" "}
              {formatLabel(previous.outcome)} ·{" "}
              {formatMoney(previous.amount_paid)}
              <p>{previous.summary}</p>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
