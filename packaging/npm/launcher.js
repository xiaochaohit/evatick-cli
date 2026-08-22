#!/usr/bin/env node

"use strict";

const { spawnSync } = require("node:child_process");

const targets = {
  "darwin-arm64": ["@evatick/cli-darwin-arm64", "eva"],
  "darwin-x64": ["@evatick/cli-darwin-x64", "eva"],
  "linux-x64": ["@evatick/cli-linux-x64", "eva"],
  "win32-x64": ["@evatick/cli-win32-x64", "eva.exe"],
};

const target = `${process.platform}-${process.arch}`;
const selected = targets[target];
if (!selected) {
  console.error(
    `EVA CLI does not support ${target}. Supported targets: ${Object.keys(targets).join(", ")}.`,
  );
  process.exit(1);
}

let executable;
try {
  executable = require.resolve(`${selected[0]}/bin/${selected[1]}`);
} catch (error) {
  console.error(
    `The EVA CLI executable for ${target} is missing. Reinstall @evatick/cli without omitting optional dependencies.`,
  );
  process.exit(1);
}

const result = spawnSync(executable, process.argv.slice(2), {
  stdio: "inherit",
});
if (result.error) {
  console.error(`Unable to start EVA CLI: ${result.error.message}`);
  process.exit(1);
}
if (result.signal) {
  process.kill(process.pid, result.signal);
}
process.exit(result.status === null ? 1 : result.status);
