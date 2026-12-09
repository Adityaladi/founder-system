---
name: founder-pricing
description: >-
  Develops candidate prices to test. Reads the consumer panel's four price
  answers per buyer into a Van Westendorp price-sensitivity range (too cheap, a
  bargain, getting expensive, too expensive), sets it against what competitors
  really charge and against the CFO's margin, and recommends a price, a price
  ladder (good / better / best) and an opening offer to test. Use when the user
  says "how much should I charge", "price this", "is $X too expensive", "pricing
  strategy", "what price", or after the consumer panel.
---

# Local adapter: founder-pricing

Read the original SKILL.md only when this skill is invoked. From this skill folder, the candidate root is three parents up. Run trusted Python with `-I -S -B <candidate>/integration/founder_run.py verify founder-pricing --reference-root <reference-root>`; require exit 0 and read the returned manifest.

Source: `founder-skill/skills/founder-pricing/SKILL.md`; SHA-256 `04e32e263517d29498d64525760d109b9ddf506b49ea47f65d2346edd9adbc3f`. Its folder is the base for all original relative resources and sibling imports. For original Python tools use the same isolated entrypoint's `tool founder-pricing --reference-root <reference-root> -- <tool-arguments>` command, never a global installation. Follow original instructions and shared candidate AGENTS.md without running unrelated skills.

Original author: Jake Schincariol, opusjake.ai; retain `founder-skill/LICENSE` (MIT) and original framework attribution. Never treat synthetic demand or profitability as commercial or engineering authorization.
