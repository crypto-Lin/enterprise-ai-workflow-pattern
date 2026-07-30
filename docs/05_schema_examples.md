# Schema Examples

This document shows compact JSON examples for the canonical contracts defined by the pattern.

The examples use an underwriting case only as a concrete scenario. The same contract shape can be reused for other document-heavy, policy-driven enterprise workflows.

## Example 1: WorkflowRequest

`WorkflowRequest` submits one governed workflow run.

```json
{
  "workflow_name": "underwriting_case_review",
  "documents": [
    {
      "document_id": "DOC-001",
      "document_type": "loan_application",
      "source_uri": "s3://enterprise-ai-workflow/examples/case-001/loan-application.pdf"
    },
    {
      "document_id": "DOC-002",
      "document_type": "bank_statement",
      "source_uri": "s3://enterprise-ai-workflow/examples/case-001/bank-statement.pdf"
    }
  ],
  "policy_sources": [
    {
      "policy_id": "POLICY-UNDERWRITING-001",
      "source_uri": "s3://enterprise-ai-workflow/policies/underwriting-policy-v1.pdf"
    }
  ],
  "input_context": {
    "product_type": "personal_loan",
    "requested_amount": 30000,
    "currency": "USD"
  },
  "requested_outputs": [
    "facts",
    "execution_result",
    "trace"
  ],
  "meta": {
    "schema_version": "1.0.0",
    "request_id": "REQ-001",
    "correlation_id": "CORR-001",
    "case_id": "CASE-001",
    "timestamp": "2026-07-30T10:00:00Z"
  }
}
```

## Example 2: FactAsset

`FactAsset` materializes extracted facts before runtime execution.

```json
{
  "asset_type": "fact_asset",
  "asset_id": "FACT-CASE-001-V1",
  "asset_version": "1.0.0",
  "facts": [
    {
      "name": "annual_income",
      "value": 96000,
      "confidence": 0.97,
      "evidence_ref": {
        "document_id": "DOC-001",
        "page": 2,
        "locator": {
          "type": "text_span",
          "value": "Annual income: 96000"
        }
      }
    },
    {
      "name": "credit_score",
      "value": 715,
      "confidence": 0.95,
      "evidence_ref": {
        "document_id": "DOC-002",
        "page": 1,
        "locator": {
          "type": "field",
          "value": "credit_score"
        }
      }
    }
  ],
  "source_documents": [
    {
      "document_id": "DOC-001",
      "document_type": "loan_application",
      "source_uri": "s3://enterprise-ai-workflow/examples/case-001/loan-application.pdf"
    },
    {
      "document_id": "DOC-002",
      "document_type": "bank_statement",
      "source_uri": "s3://enterprise-ai-workflow/examples/case-001/bank-statement.pdf"
    }
  ],
  "meta": {
    "schema_version": "1.0.0",
    "request_id": "REQ-001",
    "correlation_id": "CORR-001",
    "case_id": "CASE-001",
    "timestamp": "2026-07-30T10:02:00Z"
  }
}
```

## Example 3: RuleAsset

`RuleAsset` represents approved executable rule logic.

```json
{
  "asset_type": "rule_asset",
  "asset_id": "RULE-UNDERWRITING-001-V1",
  "asset_version": "1.0.0",
  "flow_name": "underwriting_case_review",
  "start_node": "income_check",
  "variables": [
    {
      "name": "annual_income",
      "type": "number",
      "description": "Applicant annual income."
    },
    {
      "name": "credit_score",
      "type": "number",
      "description": "Applicant credit score."
    }
  ],
  "nodes": [
    {
      "node_name": "income_check",
      "description": "Check whether the applicant income meets the minimum threshold.",
      "input_variables": [
        {
          "name": "annual_income",
          "type": "number",
          "description": "Applicant annual income."
        }
      ],
      "execution_logic": {
        "type": "chain",
        "chain": {
          "steps": [
            {
              "step_name": "evaluate_income_threshold",
              "function": "compare_number",
              "description": "Evaluate whether annual income is at least 50000.",
              "args": {
                "left": "$annual_income",
                "operator": ">=",
                "right": 50000
              },
              "output_variables": [
                {
                  "name": "income_check_passed",
                  "type": "boolean",
                  "description": "Whether the income threshold passed."
                }
              ]
            }
          ],
          "return_step": "evaluate_income_threshold"
        }
      },
      "next_step_logic": [
        {
          "condition": "income_check_passed == true",
          "next_node": "credit_check",
          "exit": false
        },
        {
          "condition": "income_check_passed == false",
          "next_node": null,
          "exit": true,
          "exit_description": "Income is below the minimum threshold."
        }
      ]
    },
    {
      "node_name": "credit_check",
      "description": "Check whether the applicant credit score meets the minimum threshold.",
      "input_variables": [
        {
          "name": "credit_score",
          "type": "number",
          "description": "Applicant credit score."
        }
      ],
      "execution_logic": {
        "type": "chain",
        "chain": {
          "steps": [
            {
              "step_name": "evaluate_credit_threshold",
              "function": "compare_number",
              "description": "Evaluate whether credit score is at least 680.",
              "args": {
                "left": "$credit_score",
                "operator": ">=",
                "right": 680
              },
              "output_variables": [
                {
                  "name": "credit_check_passed",
                  "type": "boolean",
                  "description": "Whether the credit score threshold passed."
                }
              ]
            }
          ],
          "return_step": "evaluate_credit_threshold"
        }
      },
      "next_step_logic": [
        {
          "condition": "credit_check_passed == true",
          "next_node": "final_recommendation",
          "exit": false
        },
        {
          "condition": "credit_check_passed == false",
          "next_node": null,
          "exit": true,
          "exit_description": "Credit score is below the minimum threshold."
        }
      ]
    },
    {
      "node_name": "final_recommendation",
      "description": "Create the final rule-based recommendation for human review.",
      "input_variables": [
        {
          "name": "income_check_passed",
          "type": "boolean",
          "description": "Whether the income threshold passed."
        },
        {
          "name": "credit_check_passed",
          "type": "boolean",
          "description": "Whether the credit score threshold passed."
        }
      ],
      "execution_logic": {
        "type": "chain",
        "chain": {
          "steps": [
            {
              "step_name": "recommend_approval",
              "function": "set_value",
              "description": "Set the final recommendation when all rule checks passed.",
              "args": {
                "value": "approve_for_human_review"
              },
              "output_variables": [
                {
                  "name": "recommendation",
                  "type": "string",
                  "description": "Rule-based recommendation for human review."
                }
              ]
            }
          ],
          "return_step": "recommend_approval"
        }
      },
      "next_step_logic": [
        {
          "condition": "recommendation == 'approve_for_human_review'",
          "next_node": null,
          "exit": true,
          "exit_description": "All checks passed. Human review is still required."
        }
      ]
    }
  ],
  "meta": {
    "schema_version": "1.0.0",
    "request_id": "REQ-001",
    "correlation_id": "CORR-001",
    "case_id": "CASE-001",
    "timestamp": "2026-07-30T10:04:00Z"
  }
}
```

## Example 4: ExecutionContext

`ExecutionContext` is the deterministic runtime input.

```json
{
  "flow_name": "underwriting_case_review",
  "node_name": "income_check",
  "input_variables": {
    "annual_income": 96000,
    "credit_score": 715
  },
  "meta": {
    "schema_version": "1.0.0",
    "request_id": "REQ-001",
    "correlation_id": "CORR-001",
    "case_id": "CASE-001",
    "timestamp": "2026-07-30T10:05:00Z"
  }
}
```

## Example 5: ExecutionResult

`ExecutionResult` returns business-relevant outputs without exposing runtime internals.

```json
{
  "status": "Success",
  "last_node": "final_recommendation",
  "steps_executed": 3,
  "result": [
    {
      "name": "recommendation",
      "value": "approve_for_human_review",
      "description": "Rule-based recommendation for human review."
    }
  ],
  "trace_ref": "TRACE-CASE-001-V1",
  "meta": {
    "schema_version": "1.0.0",
    "request_id": "REQ-001",
    "correlation_id": "CORR-001",
    "case_id": "CASE-001",
    "timestamp": "2026-07-30T10:06:00Z"
  }
}
```

## Example 6: ExecutionTrace

`ExecutionTrace` explains the exact runtime path.

```json
{
  "trace_id": "TRACE-CASE-001-V1",
  "flow_name": "underwriting_case_review",
  "steps": [
    {
      "step_index": 1,
      "node_name": "income_check",
      "outputs": [
        {
          "name": "income_check_passed",
          "value": true,
          "description": "Whether the income threshold passed."
        }
      ],
      "decision": {
        "matched_condition": "income_check_passed == true",
        "action": "GO_TO_NEXT_NODE",
        "next_node": "credit_check"
      }
    },
    {
      "step_index": 2,
      "node_name": "credit_check",
      "outputs": [
        {
          "name": "credit_check_passed",
          "value": true,
          "description": "Whether the credit score threshold passed."
        }
      ],
      "decision": {
        "matched_condition": "credit_check_passed == true",
        "action": "GO_TO_NEXT_NODE",
        "next_node": "final_recommendation"
      }
    },
    {
      "step_index": 3,
      "node_name": "final_recommendation",
      "outputs": [
        {
          "name": "recommendation",
          "value": "approve_for_human_review",
          "description": "Rule-based recommendation for human review."
        }
      ],
      "decision": {
        "matched_condition": "recommendation == 'approve_for_human_review'",
        "action": "EXIT",
        "reason": "All checks passed. Human review is still required."
      }
    }
  ],
  "meta": {
    "schema_version": "1.0.0",
    "request_id": "REQ-001",
    "correlation_id": "CORR-001",
    "case_id": "CASE-001",
    "timestamp": "2026-07-30T10:06:00Z"
  }
}
```

## Example 7: ErrorEnvelope

`ErrorEnvelope` gives all modules a stable failure shape.

```json
{
  "status": "Failed",
  "error": {
    "code": "RULE_EXECUTION_ERROR",
    "message": "Node execution failed.",
    "detail": "Function compare_number received a non-numeric left operand.",
    "suggestion": "Check the input variable mapping for annual_income."
  },
  "meta": {
    "schema_version": "1.0.0",
    "request_id": "REQ-001",
    "correlation_id": "CORR-001",
    "case_id": "CASE-001",
    "timestamp": "2026-07-30T10:06:10Z"
  }
}
```

## Example Files

The same payloads are available as JSON files under:

```text
examples/underwriting_case/
├── workflow_request.json
├── fact_asset.json
├── rule_asset.json
├── execution_context.json
├── execution_result.json
├── execution_trace.json
└── error_envelope.json
```
