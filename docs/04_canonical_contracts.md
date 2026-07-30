# Canonical Contracts

## Contract Thesis

The architecture becomes reusable only when cross-module exchange is defined by stable contracts.

The canonical contract surface is:

- `WorkflowRequest`
- `FactAsset`
- `RuleAsset`
- `ExecutionContext`
- `ExecutionResult`
- `ExecutionTrace`
- `ErrorEnvelope`
- `Meta`

These are the objects allowed to cross module boundaries.

---

## Shared Envelope

All canonical contracts may carry a shared `meta` object.

### Meta

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `schema_version` | string | yes | Contract version identifier. |
| `request_id` | string | yes | Unique request identifier. |
| `correlation_id` | string | yes | Cross-module trace identifier. |
| `case_id` | string | conditional | Case identifier when the workflow is case-scoped. |
| `timestamp` | string | yes | Creation or submission timestamp in ISO 8601 format. |

Semantic rules:

- `schema_version` versions the contract, not the implementation.
- `correlation_id` must remain stable across one end-to-end workflow run.
- `case_id` may be omitted only for non-case-scoped workflows.

---

## WorkflowRequest

`WorkflowRequest` is the entry contract of the workflow.

### WorkflowRequest Fields

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `workflow_name` | string | yes | Canonical workflow identifier. |
| `documents` | list | no | Input business documents. |
| `policy_sources` | list | no | Policy, rule, or knowledge sources. |
| `input_context` | object | no | Structured submission-time context. |
| `requested_outputs` | list | yes | Requested output classes such as `facts`, `execution_result`, `trace`. |
| `meta` | object | yes | Shared metadata envelope. |

### Document Item

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `document_id` | string | yes | Document identifier. |
| `document_type` | string | yes | Business document type. |
| `source_uri` | string | yes | Durable source location. |

### Policy Source Item

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `policy_id` | string | yes | Policy or rule source identifier. |
| `source_uri` | string | yes | Durable source location. |

Semantic rules:

- `WorkflowRequest` defines intent, not internal execution plan.
- Prompt text and tool instructions are not part of this contract.
- `requested_outputs` must use stable output names rather than module-specific flags.

---

## FactAsset

`FactAsset` is the canonical output of document understanding.

### FactAsset Fields

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `asset_type` | string | yes | Fixed value `fact_asset`. |
| `asset_id` | string | yes | Durable fact asset identifier. |
| `asset_version` | string | yes | Version of the asset payload. |
| `facts` | list | yes | Structured facts extracted from source materials. |
| `source_documents` | list | yes | Referenced input documents. |
| `meta` | object | yes | Shared metadata envelope. |

### Fact Item

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `name` | string | yes | Canonical fact name. |
| `value` | any | yes | Fact value. |
| `confidence` | number | no | Confidence score when available. |
| `evidence_ref` | object | no | Reference to source evidence. |

### Evidence Reference

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `document_id` | string | yes | Referenced document. |
| `page` | integer | no | Source page number. |
| `locator` | object | no | Optional spatial or textual locator. |

Semantic rules:

- `FactAsset` passes structured facts, not OCR internals or parsing steps.
- `name` must be stable enough for downstream rule consumption.
- `evidence_ref` should reference source material, not copied prompt text.

---

## RuleAsset

`RuleAsset` is the canonical output of rule compilation.

### RuleAsset Fields

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `asset_type` | string | yes | Fixed value `rule_asset`. |
| `asset_id` | string | yes | Durable rule asset identifier. |
| `asset_version` | string | yes | Version of the asset payload. |
| `flow_name` | string | yes | Flow or rule set identifier. |
| `start_node` | string | yes | Default entry node. |
| `nodes` | list | yes | Executable node definitions. |
| `variables` | list | no | Declared flow-level variables. |
| `meta` | object | yes | Shared metadata envelope. |

### Node Definition

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `node_name` | string | yes | Unique node identifier. |
| `description` | string | yes | Business purpose of the node. |
| `input_variables` | list | yes | Required runtime inputs. |
| `execution_logic` | object | yes | Structured execution logic. |
| `next_step_logic` | list | yes | Structured transition logic. |

### Execution Logic

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `type` | string | yes | Execution logic type, such as `chain`. |
| `chain` | object | conditional | Ordered steps when `type` is `chain`. |

### Transition Item

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `condition` | string | yes | Transition condition expression. |
| `next_node` | string | conditional | Next node when not exiting. |
| `exit` | boolean | yes | Whether the transition exits the flow. |
| `exit_description` | string | no | Exit reason when applicable. |

Semantic rules:

- `RuleAsset` carries approved logic, not source policy prose.
- Runtime consumers must execute `execution_logic` and `next_step_logic` as structured data.
- Node and variable names must be stable enough for deterministic execution.

---

## ExecutionContext

`ExecutionContext` is the runtime input contract.

### ExecutionContext Fields

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `flow_name` | string | yes | Selected flow or rule set. |
| `node_name` | string | yes | Entry node for execution. |
| `input_variables` | object | yes | Structured runtime variables. |
| `meta` | object | yes | Shared metadata envelope. |

Semantic rules:

- Runtime inputs must be explicit in `input_variables`.
- Missing business meaning must not be inferred from prompts or authoring history.
- `node_name` may differ from `start_node` when execution is resumed or tested mid-flow.

---

## ExecutionResult

`ExecutionResult` is the canonical runtime output contract.

### ExecutionResult Fields

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `status` | string | yes | Stable status value such as `Success`, `Warning`, or `Failed`. |
| `last_node` | string | no | Last executed node. |
| `steps_executed` | integer | no | Number of executed steps. |
| `result` | list | no | Output variables from the terminal or current node. |
| `trace_ref` | string | no | Reference to the associated execution trace. |
| `warning_msg` | string | no | Warning message when `status` is `Warning`. |
| `meta` | object | yes | Shared metadata envelope. |

### Result Item

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `name` | string | yes | Output variable name. |
| `value` | any | yes | Output value. |
| `description` | string | no | Output meaning. |

Semantic rules:

- `ExecutionResult` returns business-relevant outputs, not internal runtime state dumps.
- `status` values must be stable across implementations.
- `trace_ref` may be omitted only when trace is embedded or unavailable by design.

---

## ExecutionTrace

`ExecutionTrace` is a first-class artifact contract.

### ExecutionTrace Fields

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `trace_id` | string | yes | Durable trace identifier. |
| `flow_name` | string | yes | Executed flow identifier. |
| `steps` | list | yes | Step-by-step execution history. |
| `meta` | object | yes | Shared metadata envelope. |

### Trace Step

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `step_index` | integer | yes | Ordered step number. |
| `node_name` | string | yes | Executed node name. |
| `outputs` | list | no | Outputs produced at this step. |
| `decision` | object | yes | Transition or exit decision. |

### Decision

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `matched_condition` | string | yes | Condition that matched, or explicit no-match text. |
| `action` | string | yes | Transition action such as `GO_TO_NEXT_NODE` or `EXIT`. |
| `next_node` | string | no | Next node when applicable. |
| `reason` | string | no | Exit or warning reason when applicable. |

Semantic rules:

- `ExecutionTrace` is the audit and explanation artifact of the runtime.
- Step order must be preserved exactly as executed.
- Decision records must describe what happened, not what might have happened.

---

## ErrorEnvelope

`ErrorEnvelope` is the canonical failure contract.

### ErrorEnvelope Fields

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `status` | string | yes | Fixed failure status, typically `Failed`. |
| `error` | object | yes | Structured error payload. |
| `meta` | object | yes | Shared metadata envelope. |

### Error

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `code` | string | yes | Stable machine-usable error code. |
| `message` | string | yes | Human-readable summary. |
| `detail` | string | no | Implementation detail or diagnostic detail. |
| `suggestion` | string | no | Recovery guidance when applicable. |

Semantic rules:

- Failure handling must not depend on free-form exception text alone.
- `code` should remain stable enough for programmatic handling.
- `ErrorEnvelope` may be used by understanding, compilation, and execution modules without changing outer structure.

---

## Contract Rules

- pass assets, not prompts
- pass execution outputs, not internal runtime mechanics
- pass trace as a durable artifact, not only as logs
- keep `WorkflowRequest`, `ExecutionResult`, and `ErrorEnvelope` structurally stable
- version contracts explicitly through `schema_version` and asset version fields

---

## Summary

This document defines the canonical objects that cross architecture boundaries.

The core rule is:

`pass WorkflowRequest, FactAsset, RuleAsset, ExecutionContext, ExecutionResult, ExecutionTrace, and ErrorEnvelope across boundaries; do not pass prompts, transient model output, or hidden implementation state`
