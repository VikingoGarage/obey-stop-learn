---
name: research-levels
description: Research a problem at a depth the user chooses (level 1 basic to 5 atomic, plus an optional peripheral search) before trying again. Use it whenever the obey-stop-learn hook blocks a call, when something failed twice, when the user says a result came out wrong ("no sirve", "still broken", "looks generic"), or when they ask to research a problem at some level, even if they do not name this skill.
---

# Research levels

Retrying with small tweaks wastes time and money, and one basic manual rarely explains a real failure. The user decides how deep to look because the deeper levels cost more. The hook measures the work in the session transcript and stays closed until the level is met.

| Level | Web searches | Pages or guides opened | Links in the report | Agents | Rough time |
|---|---|---|---|---|---|
| **1 basic** | 1 | 1 | no report | 0 | 3 min |
| **2 medium** | 3 | 3 | 4 | 0 | 10 min |
| **3 advanced** | 6 | 6 | 10 | 0 | 25 min |
| **4 extreme** | 6 | 6 | 20 | 3 | 45 min |
| **5 atomic** | 6 | 6 | 35 | 6 | 1-2 h |
| **+ peripheral** | 3 more | | | | 5-10 min more |

Level 0 means the user decides to continue without research. The minimums live in `hooks/levels.json`; the user can override them in `~/.claude/obey-stop-learn/levels.json`.

## 1. Ask

Look in `~/.claude/obey-stop-learn/reports/` first: if the problem was already researched, say so. Then ask once, with `AskUserQuestion`, in the user's language. Say what failed, which level you recommend and why. Two questions:

1. **How deep?** Options: "Level 2: medium", "Level 3: advanced", "Level 4: extreme", "Level 5: atomic". For 1 or 0 they type it under "Other". Keep the word "Level" or "Nivel" and the number in each option, because the hook reads the answer.
2. **Add the peripheral search?** Options: "With peripheral" and "Without peripheral" (or "Con periférica" and "Sin periférica").

Choosing level 4 or 5 is the user's OK to launch those agents. If it was researched before and failed again, recommend a higher level. For a stray script that fails, do level 1 without asking.

## 2. Research

An opened source is a page you actually read or a guide on disk, not a search summary. Look for people who had the same problem, and for a better tool, not only a fix for the current one. For levels 4 and 5, give each agent a different angle so they do not repeat each other. For level 5, also study the wider topic the user is working on.

Installing, downloading, spending or publishing still needs the user's approval, even when the research recommends it.

## 3. Report (from level 2, or with peripheral)

Save it as `~/.claude/obey-stop-learn/reports/YYYY-MM-DD_topic.md`, without private data. Use these headings, in English or Spanish:

- `## Cause` / `## Causa`: a list of **three possible causes**, each with the test that rules it out or confirms it. Say so when one could not be tested.
- `## What others did` / `## Qué hicieron otros`: real cases, with links.
- `## Options` / `## Opciones`: at least two, with cost, time and risk.
- `## Other tools` / `## Otras herramientas` (from level 3): tools, models or plugins that solve it better.
- `## Topic study` / `## Estudio del tema` (level 5): what else you learned about the topic.
- `## Around the problem` / `## Alrededor del problema` (with peripheral): a list of at least three new options nobody was looking for, and what each is good for.
- `## What I will change` / `## Qué voy a cambiar`: a `Before:` line and a `Now:` line (`Antes:` and `Ahora:`). It has to be a different method, not the same one with another number.

Separate what you verified from what a single site claims. Do not pad the report to reach the minimums: if the material is not there, tell the user and let them lower the level.

## 4. Tell the user, then retry

Before retrying, tell them which causes you ruled out, what you found and which different method you will use. At level 1 there is no report, but say this in the chat anyway.
