# 0061 Split CLI and server repositories

## Status

Accepted.

## Decision

EVA Tick CLI owns the Python command-line client, local configuration, output
serialization, packaging, and CLI-facing tests. EVA Tick Server owns the HTTP
contract, runtime, storage, provider plugins, deployment files, and server
tests in a separate repository.

The repositories integrate only through the versioned HTTP API. The CLI must
not import server implementation code or require provider dependencies.

## Consequences

Each repository can release and test independently. Protocol changes must be
published by the server and consumed explicitly by the CLI instead of relying
on files from a shared checkout.
