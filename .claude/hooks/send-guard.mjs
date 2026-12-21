// PreToolUse hook for the send tools.
// Pass the tool call to `mailroom guard` and use its answer:
//   exit 0 -> allowed, exit 2 -> blocked (its reasons go to standard error).
// Any other answer, or no answer at all, blocks the call: the guard fails closed.
import { spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";

const input = readFileSync(0, "utf8");
const projectDir = process.env.CLAUDE_PROJECT_DIR ?? process.cwd();

// This project's own Mailroom: the installed v1.0 tool has no guard command.
const result = spawnSync("uv", ["run", "--project", projectDir, "mailroom", "guard"], {
  cwd: projectDir,
  input,
  encoding: "utf8",
});

if (result.error) {
  console.error("Could not run mailroom guard, so the send is blocked: " + result.error.message);
  process.exit(2);
}
if (result.status === 0) process.exit(0);
if (result.status === 2) {
  console.error(result.stderr.trim());
  process.exit(2);
}
console.error("mailroom guard gave an unexpected answer (exit " + result.status + "), so the send is blocked.");
console.error((result.stdout + result.stderr).trim());
process.exit(2);
