from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "market-research" / "scripts" / "profit_model.py"


def run_model(*args: str, stdin_text: str | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        input=stdin_text,
        capture_output=True,
        text=True,
        check=False,
    )


def parse_strict_json(raw: str) -> dict:
    def reject_non_rfc(const: str) -> None:
        raise ValueError(f"Invalid RFC 8259 JSON constant: {const}")

    return json.loads(raw, parse_constant=reject_non_rfc)


class TestProfitModel(unittest.TestCase):
    def test_samples_emit_strict_rfc_json_and_pass_strict(self) -> None:
        for sample_kind in ("subscription", "onetime"):
            sample_proc = run_model("--sample", sample_kind)
            self.assertEqual(sample_proc.returncode, 0, msg=sample_proc.stderr)
            sample_json = parse_strict_json(sample_proc.stdout)
            self.assertEqual(sample_json["model_type"], sample_kind)

            json_proc = run_model("--strict", "--format", "json", "--stdin", stdin_text=sample_proc.stdout)
            self.assertEqual(json_proc.returncode, 0, msg=json_proc.stderr)
            out = parse_strict_json(json_proc.stdout)
            self.assertIn("base", out["results"])

            md_proc = run_model("--strict", "--format", "markdown", "--stdin", stdin_text=sample_proc.stdout)
            self.assertEqual(md_proc.returncode, 0, msg=md_proc.stderr)
            self.assertIn("## Profit-per-period summary:", md_proc.stdout)

    def test_exact_subscription_math(self) -> None:
        spec = {
            "project": "Exact Sub Test",
            "model_type": "subscription",
            "periods": 2,
            "upfront_build_cost": {"value": 100, "source": "USER"},
            "upfront_founder_hours": {"value": 10, "source": "USER"},
            "founder_hourly_rate": {"value": 50, "source": "USER"},
            "scenarios": {
                "base": {
                    "price_per_period": {"value": 100, "source": "S1"},
                    "platform_fee_pct": {"value": 0.10, "source": "S1"},
                    "payment_fixed_fee": {"value": 0.0, "source": "S1"},
                    "variable_cogs_per_user": {"value": 10.0, "source": "S1"},
                    "new_paid_per_period": {"value": 10, "source": "S1"},
                    "churn_rate": {"value": 0.20, "source": "S1"},
                    "fixed_costs_per_period": {"value": 200, "source": "S1"},
                    "founder_hours_per_period": {"value": 10, "source": "USER"},
                }
            },
        }
        proc = run_model("--strict", "--format", "json", "--stdin", stdin_text=json.dumps(spec))
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        res = parse_strict_json(proc.stdout)["results"]["base"]
        rows = res["rows"]
        # Period 1: active=10, net_rev=1000, fees=100, cogs=100, gp=800, net_cash=600, cum_cash=-100+600=500
        self.assertAlmostEqual(rows[0]["active_paid"], 10.0)
        self.assertAlmostEqual(rows[0]["net_cash"], 600.0)
        self.assertAlmostEqual(rows[0]["cum_cash"], 500.0)
        self.assertAlmostEqual(rows[0]["econ_profit"], 100.0)
        # Period 2: retained=8, active=18, gp=1440, net_cash=1240, cum_cash=1740
        self.assertAlmostEqual(rows[1]["active_paid"], 18.0)
        self.assertAlmostEqual(rows[1]["net_cash"], 1240.0)
        self.assertAlmostEqual(rows[1]["cum_cash"], 1740.0)
        ue = res["unit_economics"]
        self.assertAlmostEqual(ue["contribution_margin_per_user"], 80.0)
        self.assertAlmostEqual(ue["breakeven_users_cash"], 2.5)
        self.assertAlmostEqual(ue["steady_state_user_cap"], 50.0)
        self.assertIsNone(ue["ltv_to_cac"])  # organic ($0 CAC) -> null in strict JSON

    def test_exact_onetime_math_and_100pct_refund_zero_cac(self) -> None:
        spec = {
            "project": "OneTime Edge",
            "model_type": "onetime",
            "periods": 1,
            "upfront_build_cost": {"value": 0, "source": "USER"},
            "scenarios": {
                "bear": {
                    "unit_price": {"value": 20, "source": "S1"},
                    "refund_rate": {"value": 1.0, "source": "S1"},
                    "platform_fee_pct": {"value": 0.30, "source": "S1"},
                    "units_sold_per_period": {"value": 10, "source": "S1"},
                    "paid_cac": {"value": 0, "source": "USER"},
                    "fixed_costs_per_period": {"value": 10, "source": "S1"},
                    "founder_hours_per_period": {"value": 0, "source": "USER"},
                }
            },
        }
        proc = run_model("--strict", "--format", "json", "--stdin", stdin_text=json.dumps(spec))
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        res = parse_strict_json(proc.stdout)["results"]["bear"]
        self.assertAlmostEqual(res["rows"][0]["net_rev"], 0.0)
        self.assertIsNone(res["rows"][0]["eff_hourly"])
        self.assertAlmostEqual(res["unit_economics"]["contribution_margin_per_unit"], 14.0)

    def test_strict_fails_with_code_2_on_missing_source(self) -> None:
        spec = {
            "project": "Missing Source",
            "model_type": "subscription",
            "periods": 1,
            "scenarios": {
                "base": {
                    "price_per_period": 20,  # missing source wrapper
                    "platform_fee_pct": {"value": 0.05, "source": "S1"},
                    "variable_cogs_per_user": {"value": 1.0, "source": "S1"},
                    "new_paid_per_period": {"value": 5, "source": "S1"},
                    "churn_rate": {"value": 0.05, "source": "S1"},
                    "fixed_costs_per_period": {"value": 10, "source": "S1"},
                }
            },
        }
        proc = run_model("--strict", "--format", "json", "--stdin", stdin_text=json.dumps(spec))
        self.assertEqual(proc.returncode, 2)
        self.assertIn("strict mode failed", proc.stderr)

    def test_validation_errors_are_clean_no_traceback(self) -> None:
        # 1. Rate passed as 5 instead of 0.05
        bad_rate = {
            "project": "Bad Rate",
            "model_type": "subscription",
            "periods": 1,
            "scenarios": {
                "base": {
                    "price_per_period": {"value": 20, "source": "S1"},
                    "platform_fee_pct": {"value": 5, "source": "S1"},
                    "variable_cogs_per_user": {"value": 1.0, "source": "S1"},
                    "new_paid_per_period": {"value": 5, "source": "S1"},
                    "churn_rate": {"value": 0.05, "source": "S1"},
                    "fixed_costs_per_period": {"value": 10, "source": "S1"},
                }
            },
        }
        proc = run_model("--stdin", stdin_text=json.dumps(bad_rate))
        self.assertEqual(proc.returncode, 1)
        self.assertIn("decimal rate in [0.0, 1.0]", proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)

        # 2. Bool passed as numeric value
        bad_rate["scenarios"]["base"]["platform_fee_pct"] = {"value": True, "source": "S1"}
        proc2 = run_model("--stdin", stdin_text=json.dumps(bad_rate))
        self.assertEqual(proc2.returncode, 1)
        self.assertNotIn("Traceback", proc2.stderr)

        # 3. Malformed JSON
        proc3 = run_model("--stdin", stdin_text="{not valid json")
        self.assertEqual(proc3.returncode, 1)
        self.assertIn("ERROR:", proc3.stderr)
        self.assertNotIn("Traceback", proc3.stderr)

        # 4. Missing input file
        proc4 = run_model("/nonexistent/path/model.json")
        self.assertEqual(proc4.returncode, 1)
        self.assertIn("ERROR:", proc4.stderr)
        self.assertNotIn("Traceback", proc4.stderr)

        # 5. Non-RFC JSON constant (NaN) rejected cleanly
        proc5 = run_model("--stdin", stdin_text='{"periods": NaN}')
        self.assertEqual(proc5.returncode, 1)
        self.assertIn("Invalid RFC 8259 JSON constant", proc5.stderr)
        self.assertNotIn("Traceback", proc5.stderr)

        # 6. Null period_unit / non-string currency rejected cleanly (no render_markdown traceback)
        bad_meta = {
            "project": "Bad Meta",
            "model_type": "subscription",
            "period_unit": None,
            "periods": 1,
            "scenarios": {
                "base": {
                    "price_per_period": {"value": 20, "source": "S1"},
                    "platform_fee_pct": {"value": 0.05, "source": "S1"},
                    "variable_cogs_per_user": {"value": 1.0, "source": "S1"},
                    "new_paid_per_period": {"value": 5, "source": "S1"},
                    "churn_rate": {"value": 0.05, "source": "S1"},
                    "fixed_costs_per_period": {"value": 10, "source": "S1"},
                }
            },
        }
        proc6 = run_model("--stdin", stdin_text=json.dumps(bad_meta))
        self.assertEqual(proc6.returncode, 1)
        self.assertIn("ERROR:", proc6.stderr)
        self.assertNotIn("Traceback", proc6.stderr)

    def test_null_source_fails_strict_and_zero_new_paid_with_mkt_spend_and_currency(self) -> None:
        # 1. Explicit `"source": null` must NOT bypass --strict as "None".
        spec = {
            "project": "Null Source",
            "model_type": "subscription",
            "currency": "€",
            "periods": 1,
            "scenarios": {
                "base": {
                    "price_per_period": {"value": 20, "source": None},
                    "platform_fee_pct": {"value": 0.05, "source": "S1"},
                    "variable_cogs_per_user": {"value": 1.0, "source": "S1"},
                    "new_paid_per_period": {"value": 0, "source": "S1"},
                    "marketing_spend_per_period": {"value": 500, "source": "S1"},
                    "churn_rate": {"value": 0.05, "source": "S1"},
                    "fixed_costs_per_period": {"value": 10, "source": "S1"},
                }
            },
        }
        proc = run_model("--strict", "--format", "json", "--stdin", stdin_text=json.dumps(spec))
        self.assertEqual(proc.returncode, 2)
        out = parse_strict_json(proc.stdout)
        price_audit = next(a for a in out["audit"] if a["param"] == "price_per_period")
        self.assertEqual(price_audit["status"], "MISSING_SOURCE")

        # 2. Marketing spend > 0 with 0 new paid users => infinite CAC (null in JSON, inf/never in markdown), never organic $0.
        base_res = out["results"]["base"]
        self.assertIsNone(base_res["unit_economics"]["effective_cac"])
        self.assertIsNone(base_res["unit_economics"]["cac_payback_periods"])
        self.assertTrue(any("effective CAC is infinite" in w for w in base_res["warnings"]))

        # 3. Markdown uses configured currency (€) in headers and organic label.
        spec["scenarios"]["base"]["price_per_period"] = {"value": 20, "source": "S1"}
        spec["scenarios"]["base"]["marketing_spend_per_period"] = {"value": 0, "source": "USER"}
        md_proc = run_model("--strict", "--format", "markdown", "--stdin", stdin_text=json.dumps(spec))
        self.assertEqual(md_proc.returncode, 0, msg=md_proc.stderr)
        self.assertIn("Eff €/hr", md_proc.stdout)
        self.assertIn("organic (€0 paid)", md_proc.stdout)


if __name__ == "__main__":
    unittest.main()
