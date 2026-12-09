---
name: founder-board
description: >-
  Your board of directors. Puts a business idea in front of a three-member board,
  each a sub-agent reading the idea through one published framework: the Offers
  lens (from Alex Hormozi's $100M Offers), the Monopoly lens (from Peter Thiel's
  Zero to One) and the Product lens (from Walter Isaacson's biography of Steve
  Jobs). Each member scores the idea, names the risks that would kill it and votes
  fund, fund with conditions, or pass. Use when the user says "test my business
  idea", "would this work", "pressure-test this", "what would a board say", "is
  this a good business", or starts the founder pack on a new idea.
---

# Local adapter: founder-board

Read the original SKILL.md only when this skill is invoked. From this skill folder, the candidate root is three parents up. Run trusted Python with `-I -S -B <candidate>/integration/founder_run.py verify founder-board --reference-root <reference-root>`; require exit 0 and read the returned manifest.

Source: `founder-skill/skills/founder-board/SKILL.md`; SHA-256 `d42a085b71a6b24370cd00e70af95e05be125cc572c4ab8e00942c7cedf6a2a3`. Its folder is the base for all original relative resources and sibling imports. For original Python tools use the same isolated entrypoint's `tool founder-board --reference-root <reference-root> -- <tool-arguments>` command, never a global installation. Follow original instructions and shared candidate AGENTS.md without running unrelated skills.

Original author: Jake Schincariol, opusjake.ai; retain `founder-skill/LICENSE` (MIT) and original framework attribution. Never treat synthetic demand or profitability as commercial or engineering authorization.
