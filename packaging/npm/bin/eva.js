#!/usr/bin/env node

"use strict";

const { main } = require("../lib/cli.js");

main(process.argv.slice(2)).catch((error) => {
  const problem = error && error.evaProblem
    ? error.evaProblem
    : {
        code: "INTERNAL_ERROR",
        message: "EVA CLI failed unexpectedly",
        retryable: false,
        exitCode: 1,
      };
  process.stderr.write(`${JSON.stringify({
    code: problem.code,
    message: problem.message,
    retryable: problem.retryable,
  })}\n`);
  process.exitCode = problem.exitCode;
});
