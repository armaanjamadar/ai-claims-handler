import { formatLabel } from "./format";

const STATUS_LABELS: Record<string, string> = {
  waiting: "Waiting",
  in_progress: "In progress",
  waiting_for_signoff: "Waiting for sign-off",
  decided: "Decided",
};

export function StatusBadge({ status }: { readonly status: string }) {
  return (
    <span className={`badge badge-${status}`}>
      {STATUS_LABELS[status] ?? formatLabel(status)}
    </span>
  );
}
