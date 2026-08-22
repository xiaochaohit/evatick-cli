"use strict";

class EvaError extends Error {
  constructor(code, message, retryable = false, exitCode = 1) {
    super(message);
    this.name = "EvaError";
    this.evaProblem = { code, message, retryable, exitCode };
  }
}

function usage(message) {
  return new EvaError("INVALID_ARGUMENT", message, false, 2);
}

module.exports = { EvaError, usage };
