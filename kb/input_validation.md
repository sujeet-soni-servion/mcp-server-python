# Input Validation
Validate every tool argument before execution: check types, ranges, length limits and allowed values. Reject empty strings, oversized input and unknown enum values with a clear error message. Never build file paths or shell commands from raw user input. Validation protects against injection and path traversal.
