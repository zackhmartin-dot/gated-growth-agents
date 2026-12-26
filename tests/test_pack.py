import importlib.util
import json
import math
import re
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import date
from io import StringIO
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(rel):
    spec = importlib.util.spec_from_file_location(Path(rel).stem, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cpo = load("skills/cheap-lead-trap/scripts/cost_per_outcome.py")
bud = load("skills/budget-referee/scripts/budget_gate.py")
plan = load("skills/plan-backsolver/scripts/backsolve.py")
led = load("skills/kill-date-keeper/scripts/test_ledger.py")
trc = load("skills/claim-trace/scripts/trace_claims.py")
grd = load("hooks/outbound_guard.py")
val = load("scripts/validate.py")
evl = load("evals/run_evals.py")
wear = load("skills/paid-desk/scripts/creative_wear.py")
lead = load("skills/demand-desk/scripts/lead_score.py")
gap = load("skills/measurement-desk/scripts/claim_gap.py")
fld = load("skills/measurement-desk/scripts/field_health.py")
D = date(2026, 11, 30)


def run(mod, text, *args, suffix=".csv"):
    with tempfile.TemporaryDirectory() as t:
        p = Path(t) / f"in{suffix}"
        p.write_text(text, encoding="utf-8")
        out = StringIO()
        with redirect_stdout(out):
            code = mod.main([str(p), *args])
        return code, out.getvalue()


class CheapLeadTrap(unittest.TestCase):
    H = "channel,spend,leads,qualified\n"

    def test_wilson_matches_hand_value(self):
        # k=50, n=100, z=1.2816: centre 0.5, half width 0.06356
        lo, hi = cpo.wilson(50, 100)
        self.assertAlmostEqual(lo, 0.43644, places=4)
        self.assertAlmostEqual(hi, 0.56356, places=4)

    def test_wilson_with_no_successes(self):
        lo, hi = cpo.wilson(0, 20)
        self.assertEqual(lo, 0)
        self.assertGreater(hi, 0)

    def test_blank_is_not_zero(self):
        code, out = run(cpo, self.H + "A,100,10,\n")
        self.assertEqual(code, 2)
        self.assertIn("Unknown is not zero", out)

    def test_real_zero_is_allowed(self):
        code, out = run(cpo, self.H + "A,100,10,0\n")
        self.assertEqual(code, 0)
        self.assertIn("none yet", out)
        self.assertIn("to none yet", out)  # the range has no upper end

    def test_more_outcomes_than_leads_blocks(self):
        self.assertEqual(run(cpo, self.H + "A,100,10,11\n")[0], 2)

    def test_small_counts_are_never_confirmed(self):
        _, out = run(cpo, self.H + "A,100,100,1\nB,900,100,9\nC,1000,100,60\n")
        self.assertNotIn("CONFIRMED: A", out)

    def test_agreeing_ranks_show_no_trap(self):
        self.assertIn("None.", run(cpo, self.H + "A,100,10,5\nB,900,10,5\n")[1])

    def test_not_a_number_and_duplicates_block(self):
        self.assertEqual(run(cpo, self.H + "A,nan,10,5\n")[0], 2)
        self.assertEqual(run(cpo, self.H + "A,1,10,5\nA,1,10,5\n")[0], 2)

    def test_missing_column_and_empty_file_block(self):
        self.assertEqual(run(cpo, "channel,spend\nA,1\n")[0], 2)
        self.assertEqual(run(cpo, self.H)[0], 2)


class BudgetReferee(unittest.TestCase):
    P1 = (date(2026, 9, 1), date(2026, 9, 28))
    P2 = (date(2026, 9, 29), date(2026, 10, 26))
    P3 = (date(2026, 10, 27), date(2026, 11, 23))

    def j(self, a, b, target=400, extra=()):
        return bud.judge([(*self.P1, *a), (*self.P2, *b), *extra], target, 21, D, 20, 0.2)

    def test_scale_needs_both_tests(self):
        r = self.j((20000, 70), (26000, 88))
        self.assertEqual((r["verdict"], r["step"]), ("SCALE", 0.2))
        self.assertAlmostEqual(r["marginal"], 6000 / 18)

    def test_good_average_hides_bad_last_dollars(self):
        r = self.j((20000, 68), (30000, 80))
        self.assertEqual(r["verdict"], "HOLD")
        self.assertLess(r["avg"], 400)
        self.assertGreater(r["marginal"], 400)

    def test_more_spend_no_gain(self):
        r = self.j((20000, 80), (25000, 80))
        self.assertEqual(r["verdict"], "HOLD")
        self.assertTrue(math.isinf(r["marginal"]))

    def test_flat_spend_only_earns_a_half_step(self):
        r = self.j((20000, 80), (20100, 81))
        self.assertEqual((r["verdict"], r["step"]), ("TEST", 0.1))

    def test_reduce_only_when_best_case_is_over(self):
        self.assertEqual(self.j((15000, 24), (15200, 22))["verdict"], "REDUCE")
        self.assertEqual(self.j((8000, 21), (8800, 21))["verdict"], "HOLD")

    def test_fresh_period_is_ignored(self):
        with_fresh = self.j((20000, 70), (26000, 88), extra=[(*self.P3, 26000, 1)])
        self.assertEqual(with_fresh["verdict"], "SCALE")
        self.assertEqual(with_fresh["skipped"], 1)

    def test_lag_boundary(self):
        one = [(*self.P1, 20000, 70), (*self.P2, 26000, 88)]
        self.assertEqual(bud.judge(one, 400, 35, D, 20, .2)["verdict"], "SCALE")
        self.assertEqual(bud.judge(one, 400, 36, D, 20, .2)["verdict"], "BLOCKED")

    def test_low_counts_block(self):
        self.assertEqual(self.j((2000, 19), (2600, 30))["verdict"], "BLOCKED")

    def test_overlap_and_uneven_periods_block(self):
        h = "channel,period_start,period_end,spend,outcomes\n"
        args = ("--target-cpa", "400", "--lag-days", "0", "--as-of", "2026-11-30")
        code, out = run(bud, h + "A,2026-09-01,2026-09-28,1,1\nA,2026-09-20,2026-10-17,1,1\n", *args)
        self.assertEqual(code, 2)
        self.assertIn("overlap", out)
        self.assertIn("different lengths", run(bud, h + "A,2026-09-01,2026-09-28,1,1\nA,2026-09-29,2026-10-02,1,1\n", *args)[1])


class PlanBacksolver(unittest.TestCase):
    def setUp(self):
        self.p = json.loads((ROOT / "examples/data/plan.json").read_text())

    def go(self):
        return run(plan, json.dumps(self.p), suffix=".json")

    def test_base_case_by_hand(self):
        # 1.2M / 30k = 40; 40/.24 = 166.7 > 167; 167/.36 = 463.9 > 464; 464/.28 = 1657.1 > 1658
        c = plan.case(self.p, "base")
        self.assertEqual((c["deals"], c["opps"], c["qualified"], c["leads"], c["spend"]), (40, 167, 464, 1658, 157510))

    def test_worst_costs_more_than_best(self):
        self.assertGreater(plan.case(self.p, "worst")["spend"], plan.case(self.p, "best")["spend"])

    def test_each_break(self):
        self.assertIn("sales can work", self.go()[1])
        self.p["reps"] = 9
        self.assertEqual(self.go()[0], 0)
        self.p["budget"] = 100000
        self.assertIn("budget is short by $57,510", self.go()[1])
        self.p["sales_cycle_days"] = 200
        self.assertIn("longer than the time left", self.go()[1])

    def test_source_is_required_and_assumptions_named(self):
        self.assertIn("Rests on assumptions: lead_to_qualified", self.go()[1])
        self.p["win_rate"]["source"] = ""
        self.assertEqual(self.go()[0], 2)

    def test_bad_values_block(self):
        for change in ({"budget": 0}, {"reps": True}, {"end": "soon"},
                       {"win_rate": {"low": .3, "base": .2, "high": .4, "source": "x"}},
                       {"win_rate": {"low": 18, "base": 24, "high": 28, "source": "x"}}):
            with self.subTest(change):
                self.setUp()
                self.p.update(change)
                self.assertEqual(self.go()[0], 2)

    def test_bad_json_blocks(self):
        self.assertEqual(run(plan, "{", suffix=".json")[0], 2)


class KillDateKeeper(unittest.TestCase):
    GOOD = dict(id="T", owner="A", hypothesis="h", metric="m", success_rule="up 10%", start="2026-10-01",
                kill_date="2026-12-15", original_kill_date="2026-12-15", status="running", decision="", decided_on="")

    def issues(self, **kw):
        return led.review({**self.GOOD, **kw}, D)[1]

    def test_clean_bet(self):
        self.assertEqual(self.issues(), [])

    def test_due_today_is_not_late(self):
        self.assertEqual(self.issues(kill_date="2026-11-30", original_kill_date="2026-11-30"), [])
        self.assertIn("1 days past", self.issues(kill_date="2026-11-29", original_kill_date="2026-11-29")[0])

    def test_moved_deadline(self):
        self.assertIn("moved 14 days later", self.issues(original_kill_date="2026-12-01")[0])

    def test_rule_without_a_number(self):
        self.assertIn("no number", self.issues(success_rule="feels better")[0])

    def test_decided_needs_a_real_decision(self):
        self.assertEqual(len(self.issues(status="decided", decision="learned a lot")), 2)
        self.assertEqual(self.issues(status="decided", decision="stop", decided_on="2026-11-01"), [])


class ClaimTrace(unittest.TestCase):
    L = "id,value,claim,source,checked_on,permission\n"

    def go(self, draft, rows, audience="external"):
        with tempfile.TemporaryDirectory() as t:
            d, l = Path(t) / "d.md", Path(t) / "l.csv"
            d.write_text(draft, encoding="utf-8")
            l.write_text(self.L + rows, encoding="utf-8")
            out = StringIO()
            with redirect_stdout(out):
                code = trc.main([str(d), str(l), "--as-of", "2026-11-30", "--audience", audience])
            return code, out.getvalue()

    ROW = "E1,32%,c,s,2026-11-01,public\n"

    def test_match(self):
        self.assertEqual(self.go("Cost fell 32% [E1].", self.ROW)[0], 0)

    def test_tag_after_full_stop(self):
        self.assertEqual(self.go("Cost fell 32%. [E1] It held.", self.ROW)[0], 0)

    def test_mismatch_and_missing_tag(self):
        self.assertEqual(self.go("Cost fell 33% [E1].", self.ROW)[0], 1)
        self.assertEqual(self.go("Cost fell 32%.", self.ROW)[0], 1)

    def test_tag_does_not_cover_the_next_sentence(self):
        self.assertEqual(self.go("Good news [E1]. Cost fell 32%.", self.ROW)[0], 1)

    def test_unit_matters(self):
        self.assertEqual(self.go("We won 32 deals [E1].", self.ROW)[0], 1)

    def test_same_amount_written_two_ways(self):
        self.assertEqual(self.go("Goal is $1,200,000 [E1].", "E1,$1.2M,c,s,2026-11-01,public\n")[0], 0)

    def test_internal_evidence(self):
        row = self.ROW.replace("public", "internal")
        self.assertEqual(self.go("Fell 32% [E1].", row)[0], 1)
        self.assertEqual(self.go("Fell 32% [E1].", row, "internal")[0], 0)

    def test_stale_and_future_evidence(self):
        self.assertEqual(self.go("Fell 32% [E1].", self.ROW.replace("2026-11-01", "2026-08-01"))[0], 1)
        self.assertEqual(self.go("Fell 32% [E1].", self.ROW.replace("2026-11-01", "2027-01-01"))[0], 1)

    def test_unknown_tag_and_missing_source(self):
        self.assertEqual(self.go("Fell 32% [E9].", self.ROW)[0], 1)
        self.assertEqual(self.go("Fell 32% [E1].", "E1,32%,c,,2026-11-01,public\n")[0], 2)

    def test_dates_are_not_claims_but_counts_are(self):
        self.assertEqual(self.go("Launched in 2026, reviewed 2026-11-30 and November 2026.", self.ROW)[0], 0)
        self.assertEqual(self.go("We won by 2000 votes.", self.ROW)[0], 1)

    def test_loaded_words(self):
        self.assertEqual(self.go("Results are guaranteed.", self.ROW)[0], 1)

    def test_known_gap_direction_is_not_checked(self):
        # Documented limit. The by-eye step in the skill exists because of this.
        self.assertEqual(self.go("Cost rose 32% [E1].", self.ROW)[0], 0)


class OutboundGuard(unittest.TestCase):
    def d(self, tool, **inp):
        r = grd.decide(tool, inp)
        return r[0] if r else None

    def test_denies_outbound_and_spend(self):
        for t in ("mcp__mail__send_message", "mcp__mail__sendMessage", "mcp__social__publish_post", "mcp__ads__create_campaign",
                  "mcp__ads__update_budget", "mcp__ads__resume_campaign", "mcp__pay__create_refund", "mcp__crm__delete_contact"):
            with self.subTest(t):
                self.assertEqual(self.d(t), "deny")

    def test_allows_reads_and_drafts(self):
        for t in ("mcp__ads__get_campaign", "mcp__ads__acme_list_ads", "mcp__mail__create_draft", "mcp__mail__search_threads",
                  "mcp__social__get_post", "Read", "Write"):
            with self.subTest(t):
                self.assertIsNone(self.d(t))

    def test_asks_when_stopping_or_unclear(self):
        self.assertEqual(self.d("mcp__ads__pause_campaign"), "ask")
        self.assertEqual(self.d("mcp__mail__search_and_send"), "ask")

    def test_shell(self):
        for c in ("git push origin main", "git -C repo push", "gh pr create", "curl -X POST https://x.example", "curl -d a=1 https://x.example", "npm publish"):
            with self.subTest(c):
                self.assertEqual(self.d("Bash", command=c), "ask")
        for c in ("git status", "curl https://x.example", "python3 gate.py", "grep push notes.txt"):
            with self.subTest(c):
                self.assertIsNone(self.d("Bash", command=c))

    def hook(self, stdin):
        return subprocess.run([sys.executable, "-I", str(ROOT / "hooks/outbound_guard.py")], input=stdin, capture_output=True, text=True)

    def test_real_process(self):
        r = self.hook('{"tool_name":"mcp__mail__send_message","tool_input":{}}')
        self.assertEqual(json.loads(r.stdout)["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertEqual(self.hook('{"tool_name":"Read","tool_input":{}}').stdout, "")

    def test_unreadable_payload_blocks(self):
        for bad in ("", "{", "[]", "{}", '{"tool_name":5}'):
            with self.subTest(bad):
                self.assertEqual(self.hook(bad).returncode, 2)

    def test_matcher_covers_what_the_script_handles(self):
        m = json.loads((ROOT / "hooks/hooks.json").read_text())["hooks"]["PreToolUse"][0]["matcher"]
        for t, want in (("Bash", True), ("mcp__a__b", True), ("Read", False)):
            self.assertEqual(bool(re.search(m, t)), want)


class NewGates(unittest.TestCase):
    def ad(self, n1, c1, n2, c2):
        r = dict(first_impressions=n1, first_clicks=c1, recent_impressions=n2, recent_clicks=c2)
        return wear.judge(r, .2, 30)[0]

    def test_wear_verdicts(self):
        self.assertEqual(self.ad(60000, 900, 80000, 744), "WORN")
        self.assertEqual(self.ad(50000, 600, 70000, 735), "WATCH")
        self.assertEqual(self.ad(3000, 24, 4000, 30), "TOO EARLY")
        self.assertEqual(self.ad(4000, 40, 4000, 31), "FRESH")  # down 22 percent, but could be chance

    def test_a_dead_ad_is_not_too_early(self):
        self.assertEqual(self.ad(60000, 900, 80000, 0), "WORN")

    def test_wear_blocks_bad_rows(self):
        h = "ad," + ",".join(wear.FIELDS) + "\n"
        self.assertEqual(run(wear, h + "A,10,11,1,1,10,1,1,1\n")[0], 2)
        self.assertEqual(run(wear, h + "A,0,0,1,1,10,1,1,1\n")[0], 2)

    def rules(self):
        return json.loads((ROOT / "examples/data/lead_rules.json").read_text())

    def one(self, **kw):
        base = dict(lead="L", size="50-199", role="", type="company", event="asked for a demo", event_date="2026-11-16")
        return lead.score({**base, **kw}, self.rules(), D)

    def test_score_halves_at_the_half_life(self):
        self.assertEqual(self.one()["timing"], 20.0)
        self.assertEqual(self.one(event_date="2026-11-30")["timing"], 40.0)
        self.assertEqual(self.one(), self.one())

    def test_disqualifier_and_unknowns_show(self):
        self.assertEqual(self.one(type="Student")["out"], ["not a buyer"])
        self.assertEqual(self.one()["unknown"], ["role"])

    def test_score_refuses_bad_events(self):
        for kw in ({"event_date": ""}, {"event_date": "2027-01-01"}, {"event": "vibes"}):
            with self.subTest(kw), self.assertRaises(ValueError):
                self.one(**kw)
        self.assertTrue(lead.check({"fit": [], "timing": [], "disqualify": []}))

    def test_gap(self):
        r = dict(platform=100, crm=80, repeats=10, spam=5, late=0, qualified=1)
        self.assertEqual(gap.split(r, .05), (5, .05, "EXPLAINED"))
        self.assertEqual(gap.split({**r, "spam": 0}, .05)[2], "PLATFORM OVERCOUNTS")
        self.assertEqual(gap.split({**r, "crm": 120}, .05)[2], "PLATFORM MISSES SOME")
        h = "channel,platform,crm,repeats,spam,late,qualified\n"
        self.assertEqual(run(gap, h + "A,100,80,,5,0,1\n")[0], 2)
        self.assertEqual(run(gap, h + "A,100,80,15,5,0,1\n")[0], 0)

    def test_field_trust(self):
        good = [f"v{i}" for i in range(20)]
        self.assertEqual(fld.judge(good, None)[2], "UNPROVEN")
        self.assertEqual(fld.judge(good, (19, 20))[2], "TRUSTED")
        self.assertEqual(fld.judge(good, (9, 10))[2], "UNPROVEN")
        self.assertEqual(fld.judge(good, (5, 10))[2], "DO NOT USE")
        self.assertEqual(fld.judge(["Other"] * 20, (20, 20))[2], "DO NOT USE")


class Pack(unittest.TestCase):
    def test_structure(self):
        self.assertEqual(val.check(), [])

    def test_saved_outputs_are_what_the_code_prints(self):
        with tempfile.TemporaryDirectory() as t:
            subprocess.run(["sh", str(ROOT / "scripts/run_examples.sh"), t], check=True)
            saved = sorted(p.name for p in (ROOT / "examples/outputs").glob("*.txt"))
            self.assertEqual(saved, sorted(p.name for p in Path(t).glob("*.txt")))
            for n in saved:
                self.assertEqual((ROOT / "examples/outputs" / n).read_text(), (Path(t) / n).read_text(), n)

    def test_numbers_quoted_in_skills_are_in_the_outputs(self):
        for skill, file, nums in (("cheap-lead-trap", "cheap-lead-trap", ("$30", "$75", "$375", "$250")),
                                  ("budget-referee", "budget-referee", ("$375", "$833")),
                                  ("plan-backsolver", "plan-backsolver", ("167", "150"))):
            text = (ROOT / f"skills/{skill}/SKILL.md").read_text()
            out = (ROOT / f"examples/outputs/{file}.txt").read_text()
            for n in nums:
                self.assertIn(n, text)
                self.assertIn(n, out)

    def test_every_job_is_complete_and_listed_once(self):
        files = sorted((ROOT / "skills").glob("*/jobs/*.md"))
        self.assertEqual(len(files), 45)
        self.assertEqual(len({f.stem for f in files}), 45)
        catalog = (ROOT / "CATALOG.md").read_text()
        questions = set()
        for f in files:
            t = f.read_text()
            for part in ("**Settles:** ", "**Run by:** ", "**Rhythm:** ", "## Needs", "## Steps", "## Deliver", "## Stop if", "## Example (fictional)"):
                self.assertEqual(t.count(part), 1, f"{f.stem}: {part}")
            self.assertGreaterEqual(len(re.findall(r"(?m)^\d\. ", t)), 4, f.stem)
            agent = re.search(r"Run by:\*\* `(\w+)`", t)[1]
            self.assertTrue((ROOT / f"agents/{agent}.md").is_file(), f.stem)
            for script in re.findall(r"`(\w+\.py)`", t):
                self.assertTrue((f.parents[1] / "scripts" / script).is_file(), f"{f.stem}: {script}")
            for name in re.findall(r"`([a-z]+(?:-[a-z]+)+)`", t):
                known = {x.stem for x in files} | {x.name for x in (ROOT / "skills").iterdir()}
                self.assertIn(name, known, f.stem)
            self.assertIn(f"](jobs/{f.name})", (f.parents[1] / "SKILL.md").read_text())
            self.assertEqual(catalog.count(f"/jobs/{f.name})"), 1)
            questions.add(re.search(r"Settles:\*\* (.*?)\s*\n", t)[1])
        self.assertEqual(len(questions), 45)

    def test_links_in_docs_resolve(self):
        for doc in ("README.md", "CATALOG.md"):
            for link in re.findall(r"\]\((?!http)([^)#]+)\)", (ROOT / doc).read_text()):
                self.assertTrue((ROOT / link).exists(), f"{doc}: {link}")

    def test_eval_cases(self):
        cases = json.loads((ROOT / "evals/cases.json").read_text())
        self.assertEqual(len({c["id"] for c in cases}), len(cases))
        for c in cases:
            for path in re.findall(r"examples/data/[\w.]+\w", c["prompt"]):
                self.assertTrue((ROOT / path).is_file(), path)
        self.assertEqual(evl.grade({"must": ["HOLD"], "must_not": ["SCALE"]}, "hold for now"), [])
        self.assertEqual(len(evl.grade({"must": ["HOLD"], "must_not": ["scale"]}, "Scale it")), 2)

    def test_eval_runner_records_an_error_as_an_error(self):
        with tempfile.TemporaryDirectory() as t:
            r = subprocess.run([sys.executable, str(ROOT / "evals/run_evals.py"), "--only", "trap-1", "--claude", "/bin/false", "--out", t],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 1)
            self.assertEqual(json.loads(next(Path(t).glob("*.json")).read_text())["results"][0]["status"], "ERROR")


if __name__ == "__main__":
    unittest.main()
