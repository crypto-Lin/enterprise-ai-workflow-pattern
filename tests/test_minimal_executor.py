import copy
import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from enterprise_ai_workflow_pattern.minimal_executor import run_workflow


EXAMPLE_DIR = ROOT / "examples" / "underwriting_case"


def load_json(name):
    with (EXAMPLE_DIR / name).open("r", encoding="utf-8") as file:
        return json.load(file)


class MinimalExecutorTest(unittest.TestCase):
    def test_underwriting_example_runs_to_human_review_recommendation(self):
        output = run_workflow(load_json("rule_asset.json"), load_json("execution_context.json"))

        self.assertNotIn("error_envelope", output)
        self.assertEqual(output["execution_result"]["status"], "Success")
        self.assertEqual(output["execution_result"]["last_node"], "final_recommendation")
        self.assertEqual(output["execution_result"]["steps_executed"], 3)
        self.assertEqual(output["execution_result"]["trace_ref"], "TRACE-CASE-001-V1")
        self.assertEqual(
            output["execution_result"]["result"][0]["value"],
            "approve_for_human_review",
        )
        self.assertEqual(len(output["execution_trace"]["steps"]), 3)

    def test_low_income_exits_at_income_check(self):
        execution_context = load_json("execution_context.json")
        execution_context = copy.deepcopy(execution_context)
        execution_context["input_variables"]["annual_income"] = 40000

        output = run_workflow(load_json("rule_asset.json"), execution_context)

        self.assertNotIn("error_envelope", output)
        self.assertEqual(output["execution_result"]["last_node"], "income_check")
        self.assertEqual(output["execution_result"]["steps_executed"], 1)
        self.assertEqual(output["execution_trace"]["steps"][0]["decision"]["action"], "EXIT")
        self.assertEqual(output["execution_result"]["result"][0]["value"], False)

    def test_invalid_numeric_input_returns_error_envelope(self):
        execution_context = load_json("execution_context.json")
        execution_context = copy.deepcopy(execution_context)
        execution_context["input_variables"]["annual_income"] = "not-a-number"

        output = run_workflow(load_json("rule_asset.json"), execution_context)

        self.assertIn("error_envelope", output)
        self.assertEqual(output["error_envelope"]["status"], "Failed")
        self.assertEqual(output["error_envelope"]["error"]["code"], "RULE_EXECUTION_ERROR")


if __name__ == "__main__":
    unittest.main()
