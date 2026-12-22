import path from "node:path";
import { rmSync } from "node:fs";

export default function globalSetup(): void {
  rmSync(path.join(import.meta.dirname, "undercover-e2e.db"), { force: true });
}
