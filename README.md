# OBEY: STOP and LEARN

**Your AI doesn't respect you? Does whatever it wants? Fails, changes one word and hands you the same thing?**

Put a brake on it. **Two failures and there is no third try until it does real research.** You choose how deep: from the basics to an army of agents.

A plugin for Claude Code.

[Leer en español](README.es.md)

Claude sometimes retries the same thing with small tweaks, over and over. Telling it "research first" in `CLAUDE.md` helps until it forgets, and "read a guide" is satisfied by one basic manual. This plugin uses hooks, so the check runs whether Claude remembers it or not.

## What it does

| When | What happens |
|---|---|
| Something fails once | Claude gets a note: find the cause, think of three, change something concrete |
| The same thing fails twice in a row | **The third attempt is blocked** until the research is done |
| You say a generated result came out wrong ("still broken", "no sirve") | Generating again is blocked until the research is done |
| The same file is edited 6 times in one request | Claude gets a note that it may be going in circles (it is not blocked) |

Claude asks you how deep to go, and the hook measures it in the session transcript:

| Level | Web searches | Pages or guides opened | Links in the report | Agents |
|---|---|---|---|---|
| 1 basic | 1 | 1 | no report | 0 |
| 2 medium | 3 | 3 | 4 | 0 |
| 3 advanced | 6 | 6 | 10 | 0 |
| 4 extreme | 6 | 6 | 20 | 3 |
| 5 atomic | 6 | 6 | 35 | 6 |
| + peripheral | 3 more | | | |

The **peripheral search** looks around the problem and has to bring back at least three new options you were not looking for. The report must list three possible causes and a "Before / Now" with a different method. Type `level 0` to continue without research.

## Install

```
/plugin marketplace add VikingoGarage/obey-stop-learn
/plugin install obey-stop-learn@obey-stop-learn
```

Start a new session afterwards. It needs Python 3.8 or newer and `sh` (on Windows, Git Bash). Without Python the brake stays off and nothing else breaks.

## Settings

Create `~/.claude/obey-stop-learn/levels.json` with only what you want to change:

```json
{
  "failures_to_block": 3,
  "levels": { "2": { "name": "medium", "searches": 2, "sources": 2, "links": 2, "agents": 0 } }
}
```

Reports are saved in `~/.claude/obey-stop-learn/reports/`. Set `OBEY_STOP_LEARN_HOME` to use another folder.

## Limits

- It measures quantity and structure, **not quality**. You judge the research from the summary.
- Levels 4 and 5 launch several agents and use a lot of your plan.
- It does not see a remote job that fails after it was accepted, or a bad result nobody complains about. Tell Claude.
- Complaints are detected with phrases in English and Spanish, so some will be missed.
- Browser and desktop control tools are never blocked.
- For a plain script it does level 1 without asking you.
- It reads the transcript format of Claude Code, which can change between versions. If it cannot read it, the call goes through.

## Privacy and safety

The hooks run locally: no network, no telemetry. They read the end of the session transcript and the reports folder, and they write nothing. The code is one file, [`hooks/brake.py`](hooks/brake.py). Read it before installing, as with any hook.

## Tests

```
python tests/test_brake.py
```

## Credits

Written with Claude Code. Two ideas came from looking at other projects; no code was copied: ruling out several hypotheses and switching method ([tanweai/pua](https://github.com/tanweai/pua)), and noticing edit loops (`loop-detect.sh` in `@tansuasici/claude-code-kit`).

By Bévolo Iván ([VikingoGarage](https://github.com/VikingoGarage)). MIT License.
