# Underwriting Case Example

This folder provides a compact example of the enterprise AI workflow pattern in an underwriting scenario.

The example demonstrates the intended contract flow:

```text
workflow_request.json
  -> fact_asset.json
  -> rule_asset.json
  -> execution_context.json
  -> execution_result.json
  -> execution_trace.json
```

`error_envelope.json` shows the stable failure shape used when any module fails.

The files are intentionally small. They are designed to show architecture boundaries, contract shape, and traceability rather than a full production underwriting policy.
