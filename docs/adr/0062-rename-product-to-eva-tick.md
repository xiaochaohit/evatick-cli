# 0062 Rename the product to EVA Tick

## Status

Accepted.

## Decision

The product brand is EVA Tick. The Python distribution and command are
`evatick`, and the import package is `evatick_cli`.

Existing versioned HTTP payload schemas and the CLI configuration schema retain
their `market.*` identifiers. A brand rename does not by itself justify a
protocol compatibility break.

## Consequences

Documentation, package metadata, environment variables, and user-facing help
use EVA Tick names. Stable wire identifiers can be renamed only through a
separate versioned migration.
