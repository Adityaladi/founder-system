---
name: founder-consumer
description: >-
  Simulates buyer reactions to a pitch using native Codex subagents (20 scenarios
  by default, 100 on request). Varies persona income, age, buying behaviour and
  objections and summarizes synthetic responses by segment, including objections,
  what could change an answer, and price hypotheses for founder-pricing. Use when
  asked to run a consumer panel, simulate buyers, or identify objections worth
  testing. Direct requests to validate demand toward tests with real customers.
---

# Local adapter: founder-consumer

Read the original SKILL.md only when this skill is invoked. From this skill folder, the candidate root is three parents up. Run trusted Python with `-I -S -B <candidate>/integration/founder_run.py verify founder-consumer --reference-root <reference-root>`; require exit 0 and read the returned manifest.

Source: `founder-skill/skills/founder-consumer/SKILL.md`; SHA-256 `6473b659d2174a36f567e5af65bbb74dfd33b6ecfa9ca21700595404eec69f7e`. Its folder is the base for all original relative resources and sibling imports. For original Python tools use the same isolated entrypoint's `tool founder-consumer --reference-root <reference-root> -- <tool-arguments>` command, never a global installation. Follow original instructions and shared candidate AGENTS.md without running unrelated skills.

Original author: Jake Schincariol, opusjake.ai; retain `founder-skill/LICENSE` (MIT) and original framework attribution. Never treat synthetic demand or profitability as commercial or engineering authorization.
