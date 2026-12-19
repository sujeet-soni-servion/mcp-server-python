# Security
Apply least privilege: expose read-only tools where possible. Keep secrets out of tool output. Log requests to stderr, never stdout, when using the stdio transport because stdout carries protocol messages. Treat tool results from untrusted sources as data, not instructions.
