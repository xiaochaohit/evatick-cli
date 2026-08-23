"use strict";

const { EvaError } = require("./errors.js");

function sleep(milliseconds) {
  return new Promise((resolve) => setTimeout(resolve, milliseconds));
}

class EvaHttpClient {
  constructor(baseUrl, timeout, retries, apiKey, version) {
    if (!(baseUrl.startsWith("http://") || baseUrl.startsWith("https://"))) {
      throw new EvaError(
        "INVALID_SERVER_URL",
        "server URL must start with http:// or https://",
      );
    }
    this.baseUrl = baseUrl.replace(/\/+$/, "");
    this.timeout = timeout;
    this.retries = retries;
    this.apiKey = apiKey;
    this.version = version;
  }

  async request(method, requestPath, payload) {
    const started = performance.now();
    for (let attempt = 0; attempt <= this.retries; attempt += 1) {
      const remaining = this.timeout * 1000 - (performance.now() - started);
      if (remaining <= 0) {
        throw new EvaError(
          "TIMEOUT",
          `server call exceeded the ${this.timeout} second total timeout`,
          true,
        );
      }
      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), remaining);
      try {
        const body = payload === undefined ? undefined : JSON.stringify(payload);
        const response = await fetch(`${this.baseUrl}${requestPath}`, {
          method,
          body,
          signal: controller.signal,
          headers: {
            Accept: "application/json",
            "User-Agent": `eva/${this.version}`,
            ...(this.apiKey ? { Authorization: `Bearer ${this.apiKey}` } : {}),
            ...(body ? { "Content-Type": "application/json" } : {}),
          },
        });
        const text = await response.text();
        let parsed;
        try { parsed = JSON.parse(text); } catch {
          if (response.ok) {
            throw new EvaError(
              "INVALID_SERVER_RESPONSE",
              "server returned invalid JSON",
            );
          }
          parsed = {};
        }
        if (!response.ok) {
          const retryable = Boolean(parsed.retryable) || [429, 502, 503, 504].includes(response.status);
          if (retryable && attempt < this.retries) {
            await sleep(Math.min(250 * (2 ** attempt), remaining));
            continue;
          }
          throw new EvaError(
            String(parsed.code || "HTTP_ERROR"),
            String(parsed.detail || `server returned HTTP ${response.status}`),
            retryable,
          );
        }
        if (!parsed || Array.isArray(parsed) || typeof parsed !== "object") {
          throw new EvaError(
            "INVALID_SERVER_RESPONSE",
            "server returned a non-object JSON response",
          );
        }
        return parsed;
      } catch (error) {
        if (error && error.evaProblem) throw error;
        if (attempt < this.retries) {
          await sleep(Math.min(250 * (2 ** attempt), remaining));
          continue;
        }
        throw new EvaError("SERVER_UNAVAILABLE", "EVA service is unavailable", true);
      } finally {
        clearTimeout(timer);
      }
    }
    throw new Error("HTTP retry loop exhausted");
  }

  async resolve(query, instrumentType, capability, venue) {
    const canonicalParts = query.split(":", 4);
    if (
      canonicalParts.length === 4 &&
      canonicalParts[1] === instrumentType &&
      (!venue || canonicalParts[2].toUpperCase() === venue.toUpperCase())
    ) return query;
    const response = await this.request("POST", "/v1/instrument-resolve", {
      query,
      context: {
        instrument_type: instrumentType,
        capability,
        ...(venue ? { venue } : {}),
      },
    });
    const data = response.data || {};
    const instrumentId = data.instrument && data.instrument.instrument_id;
    if (data.status === "resolved" && typeof instrumentId === "string") return instrumentId;
    throw new EvaError(
      data.status === "ambiguous" ? "AMBIGUOUS_INSTRUMENT" : "INSTRUMENT_NOT_FOUND",
      "instrument input did not resolve to one supported instrument",
    );
  }
}

module.exports = { EvaHttpClient };
