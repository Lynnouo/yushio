#!/usr/bin/env node
// Node entry point. Use the same isolated Python 3 implementation and exit status.
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const script = fileURLToPath(new URL("./build_audit_data.py", import.meta.url));
const command = process.platform === "win32" ? "python" : "python3";
const result = spawnSync(command, ["-I", "-B", script, ...process.argv.slice(2)], {
  stdio: "inherit",
  shell: false,
});
if (result.error) console.error("无法运行生成器，请确认 Python 3 和脚本可用。");
process.exitCode = result.status ?? 1;
