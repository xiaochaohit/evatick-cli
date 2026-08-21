# 0062 Adopt the EVA product identity

## Status

Accepted.

## Decision

The product brand is EVA. The public command is `eva`; the Python distribution
remains `evatick`, and the import package remains `evatick_cli`.

Configuration and HTTP payload schemas use the `eva.*` namespace. User-facing
configuration uses the `EVA_*` environment-variable prefix and the `eva`
configuration directory.

## Consequences

Documentation, installers, environment variables, user agents, and help output
use EVA consistently.
