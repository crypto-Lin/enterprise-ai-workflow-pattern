"""A small deterministic executor for the example RuleAsset contract.

This module is intentionally narrow. It exists to demonstrate the pattern
boundary: approved rule assets can be executed without prompts or runtime
model calls.
"""

from __future__ import annotations

import argparse
import json
import re
from copy import deepcopy
from pathlib import Path
from typing import Any


class ExecutionError(Exception):
    """Raised when the deterministic executor cannot run the given asset."""


def run_workflow(rule_asset: dict[str, Any], execution_context: dict[str, Any]) -> dict[str, Any]:
    """Run a rule asset against an execution context.

    Returns either:
    - {"execution_result": ..., "execution_trace": ...}
    - {"error_envelope": ...}
    """

    try:
        return _run_workflow(rule_asset, execution_context)
    except ExecutionError as exc:
        return {"error_envelope": _error_envelope(str(exc), execution_context.get("meta", {}))}


def _run_workflow(rule_asset: dict[str, Any], execution_context: dict[str, Any]) -> dict[str, Any]:
    flow_name = execution_context["flow_name"]
    current_node = execution_context["node_name"]
    context = deepcopy(execution_context.get("input_variables", {}))
    meta = deepcopy(execution_context.get("meta", {}))
    nodes = {node["node_name"]: node for node in rule_asset.get("nodes", [])}

    if current_node not in nodes:
        raise ExecutionError(f"Node not found: {current_node}")

    max_steps = max(len(nodes) + 5, 10)
    trace_steps: list[dict[str, Any]] = []
    last_outputs: list[dict[str, Any]] = []

    for step_index in range(1, max_steps + 1):
        node = nodes[current_node]
        last_outputs = _execute_node(node, context)
        decision = _match_transition(node.get("next_step_logic", []), context)

        trace_steps.append(
            {
                "step_index": step_index,
                "node_name": current_node,
                "outputs": last_outputs,
                "decision": decision,
            }
        )

        if decision["action"] == "EXIT":
            trace_id = _trace_id(meta)
            return {
                "execution_result": {
                    "status": "Success",
                    "last_node": current_node,
                    "steps_executed": step_index,
                    "result": last_outputs,
                    "trace_ref": trace_id,
                    "meta": meta,
                },
                "execution_trace": {
                    "trace_id": trace_id,
                    "flow_name": flow_name,
                    "steps": trace_steps,
                    "meta": meta,
                },
            }

        next_node = decision.get("next_node")
        if not next_node:
            raise ExecutionError(f"Transition did not provide a next node from {current_node}")
        if next_node not in nodes:
            raise ExecutionError(f"Next node not found: {next_node}")

        current_node = next_node

    raise ExecutionError(f"Max execution steps exceeded: {max_steps}")


def _execute_node(node: dict[str, Any], context: dict[str, Any]) -> list[dict[str, Any]]:
    chain = node["execution_logic"]["chain"]
    outputs_by_step: dict[str, list[dict[str, Any]]] = {}

    for step in chain["steps"]:
        value = _execute_function(step["function"], step.get("args", {}), context)
        output_variables = step.get("output_variables") or []
        step_outputs = []

        if not output_variables:
            output_name = step["step_name"]
            context[output_name] = value
            step_outputs.append({"name": output_name, "value": value})
        else:
            for output_variable in output_variables:
                name = output_variable["name"]
                context[name] = value
                step_outputs.append(
                    {
                        "name": name,
                        "value": value,
                        "description": output_variable.get("description"),
                    }
                )

        outputs_by_step[step["step_name"]] = step_outputs

    return_step = chain["return_step"]
    if return_step not in outputs_by_step:
        raise ExecutionError(f"Return step not found: {return_step}")

    return outputs_by_step[return_step]


def _execute_function(function_name: str, args: dict[str, Any], context: dict[str, Any]) -> Any:
    if function_name == "compare_number":
        left = _resolve_arg(args.get("left"), context)
        right = _resolve_arg(args.get("right"), context)
        operator = args.get("operator")
        return _compare_number(left, operator, right)

    if function_name == "set_value":
        return _resolve_arg(args.get("value"), context)

    raise ExecutionError(f"Unsupported function: {function_name}")


def _resolve_arg(value: Any, context: dict[str, Any]) -> Any:
    if isinstance(value, str) and value.startswith("$"):
        variable_name = value[1:]
        if variable_name not in context:
            raise ExecutionError(f"Missing input variable: {variable_name}")
        return context[variable_name]
    return value


def _compare_number(left: Any, operator: str, right: Any) -> bool:
    if not isinstance(left, (int, float)) or not isinstance(right, (int, float)):
        raise ExecutionError("Function compare_number received a non-numeric operand.")

    if operator == ">=":
        return left >= right
    if operator == ">":
        return left > right
    if operator == "<=":
        return left <= right
    if operator == "<":
        return left < right
    if operator == "==":
        return left == right
    if operator == "!=":
        return left != right

    raise ExecutionError(f"Unsupported numeric operator: {operator}")


def _match_transition(transitions: list[dict[str, Any]], context: dict[str, Any]) -> dict[str, Any]:
    for transition in transitions:
        if _evaluate_condition(transition["condition"], context):
            if transition.get("exit"):
                return {
                    "matched_condition": transition["condition"],
                    "action": "EXIT",
                    "reason": transition.get("exit_description"),
                }

            return {
                "matched_condition": transition["condition"],
                "action": "GO_TO_NEXT_NODE",
                "next_node": transition.get("next_node"),
            }

    return {
        "matched_condition": "NO_MATCH",
        "action": "EXIT",
        "reason": "No transition condition matched.",
    }


def _evaluate_condition(expression: str, context: dict[str, Any]) -> bool:
    match = re.fullmatch(r"\s*([A-Za-z_][A-Za-z0-9_]*)\s*==\s*(.+?)\s*", expression)
    if not match:
        raise ExecutionError(f"Unsupported condition expression: {expression}")

    left_name, expected_literal = match.groups()
    expected = _parse_literal(expected_literal)

    if left_name not in context:
        raise ExecutionError(f"Missing condition variable: {left_name}")

    return context[left_name] == expected


def _parse_literal(value: str) -> Any:
    value = value.strip()

    if value == "true":
        return True
    if value == "false":
        return False
    if value == "null":
        return None
    if (value.startswith("'") and value.endswith("'")) or (
        value.startswith('"') and value.endswith('"')
    ):
        return value[1:-1]

    try:
        if "." in value:
            return float(value)
        return int(value)
    except ValueError as exc:
        raise ExecutionError(f"Unsupported condition literal: {value}") from exc


def _trace_id(meta: dict[str, Any]) -> str:
    case_id = meta.get("case_id")
    if case_id:
        return f"TRACE-{case_id}-V1"
    request_id = meta.get("request_id", "LOCAL")
    return f"TRACE-{request_id}-V1"


def _error_envelope(message: str, meta: dict[str, Any]) -> dict[str, Any]:
    return {
        "status": "Failed",
        "error": {
            "code": "RULE_EXECUTION_ERROR",
            "message": "Node execution failed.",
            "detail": message,
            "suggestion": "Check the rule asset, input variables, and transition conditions.",
        },
        "meta": meta,
    }


def _load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the minimal deterministic workflow executor.")
    parser.add_argument("rule_asset", type=Path)
    parser.add_argument("execution_context", type=Path)
    args = parser.parse_args()

    output = run_workflow(_load_json(args.rule_asset), _load_json(args.execution_context))
    print(json.dumps(output, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
