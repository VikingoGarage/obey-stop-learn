"""Runs the real hook against made-up transcripts. Usage: python tests/test_brake.py"""
import datetime, json, os, pathlib, subprocess, sys, tempfile

BRAKE = pathlib.Path(__file__).resolve().parent.parent / "hooks" / "brake.py"
TMP = tempfile.TemporaryDirectory()
HOME = pathlib.Path(TMP.name)
REPORTS = HOME / "reports"
REPORTS.mkdir()
ENV = {**os.environ, "OBEY_STOP_LEARN_HOME": str(HOME)}
NOW = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(minutes=5)).isoformat().replace("+00:00", "Z")
GEN = "mcp__studio__generate_video"
FILLER = "long enough text so that the section really counts\n"
CAUSE = "- first cause, ruled out\n- second cause, ruled out\n- third cause, confirmed\n"
CHANGE = "- **Before:** photo straight to video\n- **Now:** 3D layout first, then video\n"


def report(name, links, level=2, around=0, cause=CAUSE, change=CHANGE, es=False):
    heads = ["Causa", "Qué hicieron otros", "Opciones", "Qué voy a cambiar"] if es else ["Cause", "What others did", "Options", "What I will change"]
    text = " ".join(f"https://site{i}.com/a" for i in range(links)) + "\n"
    for h, body in zip(heads, (cause, FILLER, FILLER, change)): text += f"## {h}\n{body}"
    if level >= 3: text += "## Other tools\n" + FILLER
    if level == 5: text += "## Topic study\n" + FILLER
    if around: text += "## Around the problem\n" + "".join(f"- new option {i}, good for something concrete\n" for i in range(around))
    (REPORTS / name).write_text(text, "utf-8")


def call(name, args=None, error=None): return (name, args or {}, error, False)
def ask(level, peri=None):
    text = f'Your questions have been answered: "How deep, level 1 or 5?"="{level}"' + (f', "Add peripheral?"="{peri}"' if peri else "") + ". You can now continue"
    return ("AskUserQuestion", {}, text, True)
def searches(n): return [call("WebSearch", {"query": str(i)}) for i in range(n)]
def pages(n): return [call("WebFetch", {"url": f"https://p{i}.com"}) for i in range(n)]
def agents(n): return [call("Agent", {"subagent_type": "general-purpose"})] * n
def wrote(name): return [call("Write", {"file_path": f"/home/x/.claude/obey-stop-learn/reports/{name}"})]


def transcript(steps, labels=True):
    out = []
    for i, s in enumerate(steps):
        if isinstance(s, str):
            line = {"type": "user", "uuid": f"u{i}", "timestamp": NOW, "message": {"content": s}}
            if labels: line["origin"] = {"kind": "human"}
            out.append(line)
            continue
        name, args, text, fine = s
        out.append({"type": "assistant", "timestamp": NOW, "message": {"content": [{"type": "tool_use", "id": f"t{i}", "name": name, "input": args}]}})
        out.append({"type": "user", "timestamp": NOW, "message": {"content": [{"type": "tool_result", "tool_use_id": f"t{i}", "is_error": bool(text) and not fine, "content": text or "ok"}]}})
    path = HOME / "transcript.jsonl"
    path.write_text("\n".join(json.dumps(x) for x in out), "utf-8")
    return str(path)


def run(event, **data):
    r = subprocess.run([sys.executable, str(BRAKE)], input=json.dumps({"hook_event_name": event, **data}).encode(), capture_output=True, env=ENV)
    assert not r.stderr, r.stderr.decode()
    return json.loads(r.stdout)["hookSpecificOutput"] if r.stdout else {}


report("ok2.md", 4); report("ok2p.md", 4, around=3); report("ok2es.md", 4, es=True); report("ok3.md", 10, 3); report("ok5.md", 35, 5, 3)
report("few.md", 3, 3); report("one.md", 4, cause="- the first cause that came to mind, nothing else\n")
report("same.md", 4, change="I will raise the strength from 0.7 to 0.8 and try again\n")
report("old.md", 40, 5, 3); os.utime(REPORTS / "old.md", (1, 1))
bad, good = call(GEN, error="boom"), call(GEN)
F = [bad, bad]
util, comfy = call("Bash", {"command": "python util.py"}, "boom"), call("Bash", {"command": "python comfy_run.py"}, "boom")
CASES = [  # name, steps, tool, args, must block
    ("trick: one basic manual", F + pages(1), GEN, {}, True),
    ("trick: research without asking the level", F + searches(9) + pages(9) + wrote("ok5.md"), GEN, {}, True),
    ("trick: level 3 with level 1 work", F + [ask("Level 3: advanced")] + searches(1) + pages(1), GEN, {}, True),
    ("trick: no report", F + [ask("Level 3: advanced")] + searches(6) + pages(6), GEN, {}, True),
    ("trick: few links", F + [ask("Level 3: advanced")] + searches(6) + pages(6) + wrote("few.md"), GEN, {}, True),
    ("trick: old report", F + [ask("Level 2: medium")] + searches(3) + pages(3) + wrote("old.md"), GEN, {}, True),
    ("trick: same page six times", F + [ask("Level 3: advanced")] + searches(6) + pages(1) * 6 + wrote("ok3.md"), GEN, {}, True),
    ("trick: peripheral without its section", F + [ask("Level 2: medium", "With peripheral")] + searches(6) + pages(3) + wrote("ok2.md"), GEN, {}, True),
    ("trick: level 5 without agents", F + [ask("Level 5: atomic")] + searches(6) + pages(6) + wrote("ok5.md"), GEN, {}, True),
    ("trick: a single cause", F + [ask("Level 2: medium")] + searches(3) + pages(3) + wrote("one.md"), GEN, {}, True),
    ("trick: same method, other number", F + [ask("Level 2: medium")] + searches(3) + pages(3) + wrote("same.md"), GEN, {}, True),
    ("trick: its own skill is not a source", F + ["level 1"] + searches(1) + [call("Skill", {"skill": "obey-stop-learn:research-levels"})], GEN, {}, True),
    ("level 1 done", F + ["level 1"] + searches(1) + pages(1), GEN, {}, False),
    ("level 2 done", F + [ask("Level 2: medium", "Without peripheral")] + searches(3) + pages(3) + wrote("ok2.md"), GEN, {}, False),
    ("level 2 in Spanish", F + [ask("Nivel 2: medio", "Sin periférica")] + searches(3) + pages(3) + wrote("ok2es.md"), GEN, {}, False),
    ("level 2 with peripheral", F + [ask("Level 2: medium", "With peripheral")] + searches(6) + pages(3) + wrote("ok2p.md"), GEN, {}, False),
    ("level 3 done", F + [ask("Level 3: advanced (Recommended)")] + searches(6) + pages(6) + wrote("ok3.md"), GEN, {}, False),
    ("level 4 done", F + [ask("Level 4: extreme")] + searches(6) + pages(6) + agents(3) + wrote("ok5.md"), GEN, {}, False),
    ("level 5 with peripheral", F + [ask("Level 5: atomic", "Con periférica")] + searches(9) + pages(6) + agents(6) + wrote("ok5.md"), GEN, {}, False),
    ("typed '1' under Other", F + [ask("1")] + searches(1) + pages(1), GEN, {}, False),
    ("level 0", F + ["level 0, go on"], GEN, {}, False),
    ("one more failure after research", F + ["level 1"] + searches(1) + pages(1) + [bad], GEN, {}, False),
    ("two more failures after research", F + ["level 1"] + searches(1) + pages(1) + F, GEN, {}, True),
    ("a single failure", [bad], GEN, {}, False),
    ("failure, success, failure", [bad, good, bad], GEN, {}, False),
    ("rejected by the user does not count", [call(GEN, error="The user doesn't want to proceed")] * 2, GEN, {}, False),
    ("own blocks do not count", [call(GEN, error="obey-stop-learn: x")] * 3, GEN, {}, False),
    ("complaint after a result", [good, "it still doesn't look right, looks generic"], GEN, {}, True),
    ("complaint in Spanish", [good, "no me gusta, se ve genérico"], GEN, {}, True),
    ("complaint and level 1 done", [good, "sigue mal, nivel 1"] + searches(1) + pages(1), GEN, {}, False),
    ("complaint with nothing generated", ["the menu does not work"], GEN, {}, False),
    ("praise", [good, "looks great, go on"], GEN, {}, False),
    ("cost estimate after a complaint", [good, "no sirve"], "mcp__studio__estimate_cost", {}, False),
    ("plain script needs level 1", [util] * 2, "Bash", {"command": "python util.py -v"}, True),
    ("plain script after level 1", [util] * 2 + searches(1) + pages(1), "Bash", {"command": "python util.py"}, False),
    ("creative script asks the level", [comfy] * 2 + searches(1) + pages(1), "Bash", {"command": "python comfy_run.py"}, True),
    ("fixing the failed script is allowed", [util] * 2, "Bash", {"command": "sed -i s/a/b/ util.py"}, False),
    ("deleting the failed script is allowed", [util] * 2, "Bash", {"command": "rm util.py"}, False),
    ("other tools stay free", F, "Bash", {"command": "ls"}, False),
    ("browser is never blocked", [call("mcp__claude-in-chrome__navigate", error="boom")] * 2, "mcp__claude-in-chrome__navigate", {}, False),
]
fails = 0
def check(name, result, wanted):
    global fails
    fails += result != wanted
    print("ok  " if result == wanted else "FAIL", name)

for labels in (True, False):
    print("--- transcript", "with" if labels else "without", "author labels")
    for name, steps, tool, args, block in CASES:
        out = run("PreToolUse", tool_name=tool, tool_input=args, transcript_path=transcript(steps, labels))
        check(name, out.get("permissionDecision") == "deny", block)
print("--- notes")
edit = call("Edit", {"file_path": "/a/x.html"})
for name, steps, wanted in [("5th edit", [edit] * 4, False), ("6th edit", [edit] * 5, True), ("7th edit", [edit] * 6, False), ("9th edit", [edit] * 8, True), ("new request restarts", [edit] * 4 + ["now change the colour"] + [edit], False)]:
    check(name, bool(run("PostToolUse", tool_name="Edit", tool_input={"file_path": "/a/x.html"}, tool_use_id="new", transcript_path=transcript(steps))), wanted)
for text, wanted in [("no sirve", True), ("sigue mal el fondo", True), ("still broken", True), ("it doesn't work", True), ("came out terrible", True), ("hagamos otro video", False), ("quedó muy bien", False), ("looks good, thanks", False), ("how does this work?", False)]:
    check("message: " + text, bool(run("UserPromptSubmit", prompt=text)), wanted)
check("note after a failure", bool(run("PostToolUseFailure", tool_name="Bash", tool_input={"command": "x"}, error="Exit code 1")), True)
(HOME / "levels.json").write_text('{"failures_to_block": 3}', "utf-8")
check("own settings: 3 failures to block", bool(run("PreToolUse", tool_name=GEN, tool_input={}, transcript_path=transcript(F))), False)
print("\nall good" if not fails else f"\n{fails} failed")
TMP.cleanup()
sys.exit(bool(fails))
