import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from _load import ROOT, SKILLS_DIR


def run(*args):
    return subprocess.run(
        [sys.executable] + list(args),
        cwd=ROOT,
        text=True,
        encoding="utf-8",
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=True,
    )


class CodexSmoke(unittest.TestCase):
    def test_quick_panel_to_pricing_cfo_and_plan(self):
        work = tempfile.mkdtemp(prefix="founder-smoke-")
        try:
            founder = os.path.join(work, "founder")
            panel_dir = os.path.join(founder, "panel")
            os.makedirs(founder)
            shutil.copyfile(
                os.path.join(SKILLS_DIR, "founder-consumer", "customer.example.json"),
                os.path.join(work, "customer.json"),
            )
            shutil.copyfile(
                os.path.join(SKILLS_DIR, "founder-consumer", "pitch.example.md"),
                os.path.join(work, "pitch.md"),
            )
            shutil.copyfile(
                os.path.join(SKILLS_DIR, "founder-cfo", "example.json"),
                os.path.join(founder, "numbers.json"),
            )
            with open(os.path.join(founder, "idea.md"), "w", encoding="utf-8") as fh:
                fh.write("# Smoke Test Business\n\nSynthetic compatibility smoke test.\n")

            panel_tool = os.path.join(SKILLS_DIR, "founder-consumer", "panel.py")
            created = run(
                panel_tool, "--dir", panel_dir, "init",
                "--customer", os.path.join(work, "customer.json"),
                "--pitch", os.path.join(work, "pitch.md"),
                "--n", "20", "--seed", "7",
            )
            self.assertIn("20 synthetic buyer scenarios", created.stdout)
            prompts = run(panel_tool, "--dir", panel_dir, "prompts", "--wave", "3")
            self.assertIn("20 synthetic buyer briefs", prompts.stdout)
            self.assertIn("wave 1:", prompts.stdout)

            answer_dir = os.path.join(panel_dir, "answers")
            for i in range(1, 21):
                pid = "P%03d" % i
                answer = {
                    "id": pid,
                    "buys": i <= 10,
                    "reason_code": "quality" if i <= 10 else "price",
                    "reason": "synthetic smoke fixture",
                    "purchases_first_month": 2 if i <= 10 else 0,
                    "would_change_my_mind": "" if i <= 10 else "a lower price",
                    "price_too_cheap": 3.0,
                    "price_cheap": 4.0,
                    "price_expensive": 6.0,
                    "price_too_expensive": 8.0,
                }
                reply = os.path.join(work, "reply.json") if i == 1 else os.path.join(answer_dir, pid + ".json")
                with open(reply, "w", encoding="utf-8-sig") as fh:
                    json.dump(answer, fh)
                if i == 1:
                    run(panel_tool, "--dir", panel_dir, "save", pid, "--reply-file", reply)

            run(panel_tool, "--dir", panel_dir, "check")
            run(panel_tool, "--dir", panel_dir, "tally")
            with open(os.path.join(panel_dir, "results.md"), encoding="utf-8") as fh:
                report = fh.read()
            self.assertIn("synthetic buyer scenarios", report)
            self.assertIn("not customers or empirical market evidence", report)

            pricing_tool = os.path.join(SKILLS_DIR, "founder-pricing", "van_westendorp.py")
            run(pricing_tool, os.path.join(panel_dir, "answers"), "--price", "6.50",
                "--out", os.path.join(founder, "pricing-curve.md"))
            cfo_tool = os.path.join(SKILLS_DIR, "founder-cfo", "unit_economics.py")
            run(cfo_tool, os.path.join(founder, "numbers.json"), "--out", os.path.join(founder, "cfo.md"))
            plan_tool = os.path.join(SKILLS_DIR, "founder-plan", "compile.py")
            result = run(plan_tool, "--dir", founder)
            self.assertIn("Verdict:", result.stdout)
            with open(os.path.join(founder, "business-plan.md"), encoding="utf-8") as fh:
                plan = fh.read()
            self.assertIn("Synthetic scenario screen", plan)
            self.assertIn("synthetic model-generated scenarios, not market evidence", plan)
        finally:
            shutil.rmtree(work)


if __name__ == "__main__":
    unittest.main()
