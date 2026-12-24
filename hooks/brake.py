"""obey-stop-learn: no third attempt without real research.

PostToolUseFailure  note after each failure
PreToolUse          blocks what failed twice in a row until the research level chosen by the user is met
PostToolUse         note when the same file is edited many times in one request
UserPromptSubmit    note when the user says a result came out wrong

Everything is measured from the session transcript. No network, no telemetry.
If this script breaks, the tool call goes through."""
import datetime, json, os, pathlib, re, sys, unicodedata

HERE = pathlib.Path(__file__).resolve().parent
HOME = pathlib.Path(os.environ.get("OBEY_STOP_LEARN_HOME") or pathlib.Path.home() / ".claude" / "obey-stop-learn")
REPORTS = HOME / "reports"
TAIL = 6_000_000  # only the end of the transcript is read, to stay fast
MARK = "obey-stop-learn: "

NEVER_BLOCK = re.compile(r"^mcp__(ccd_|claude-in-chrome|Claude_Browser|computer-use|visualize|terminal|.*(chrome-devtools|playwright|docs__))", re.I)
NOT_A_FAILURE = re.compile(r"obey-stop-learn: |InputValidationError|user doesn't want|user rejected|permission|requires approval|interrupted", re.I)
GUIDE = re.compile(r"(guide|gu[ií]a|manual|docs|references|skills[\\/]|SKILL\.md|README).*\.md$|(SKILL|README)\.md$", re.I)
GENERATES = re.compile(r"^mcp__.*(generate_(video|image|audio|3d|music)|text_to_(speech|video|image)|image_to_video|render)", re.I)
RUNS = re.compile(r"(?:\b(?:python[\d.]*|py|node|deno|bun|ruby|bash|sh|powershell|pwsh|blender)(?:\.exe)?[\"']?\s+[^\n;|&]*?|(?:^|[;|&\n])\s*[\"']?(?:[^\s;|&\"']*[\\/])?)"
                  r"(?<![\w\-])([\w\-]+\.(?:py|js|mjs|ts|rb|ps1|bat|sh|blend))\b")
COMPLAINT = re.compile(
    r"\bno (me |te |le |nos )?(sirve|gusta|gusto|anda|funciona|funciono|sale|salio|quedo|cumple|es lo que)"
    r"|\bsigue (mal|igual|fallando|saliendo|sin|feo)|\b(otra vez|de nuevo) (lo mismo|mal|igual|fall|sale|salio)|\bvolvio a (fallar|salir|pasar)"
    r"|\b(esta|salio|quedo|sale|queda|se ve|se escucha) (muy |re |todo |toda |super )?(mal|feo|fea|horrible|falso|falsa|generico|generica|raro|rara|pesimo)\b"
    r"|\bno se parece"
    r"|\bstill (broken|wrong|bad|fail\w*|not (working|right|good)|doesn.?t|does not|the same)|\b(doesn.?t|does not|didn.?t|did not|not) work(ing)?\b"
    r"|\b(came out|turned out|looks?|sounds?) (really |so |very |too )?(bad|wrong|awful|terrible|ugly|fake|generic|off|horrible)\b"
    r"|\bsame (error|problem|issue|thing) again|\bfailed again|\bnot what i (asked|wanted)|\bi don.?t like (it|this|how)|\bhorrible\b")
SECTIONS = {"cause": ("Cause", "Causa"), "others": ("What others did", "Qué hicieron otros"), "options": ("Options", "Opciones"),
            "tools": ("Other tools", "Otras herramientas"), "study": ("Topic study", "Estudio del tema"),
            "around": ("Around the problem", "Alrededor del problema"), "change": ("What I will change", "Qué voy a cambiar")}


def config():
    cfg = json.loads((HERE / "levels.json").read_text("utf-8"))
    mine = HOME / "levels.json"
    if mine.is_file():
        extra = json.loads(mine.read_text("utf-8"))
        cfg["levels"].update(extra.pop("levels", {}))
        cfg.update(extra)
    return cfg


def plain(text):
    text = re.sub(r"<(system-reminder|pasted_content)\b.*?</\1>", " ", text, flags=re.S)[:1500].lower()
    return "".join(c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn")


def choice(text):
    """(level or None, peripheral True/False/None) written by the user."""
    text = plain(text)
    levels = set(re.findall(r"\b(?:nivel|level)\s*([0-5])\b", text))
    peri = None if "periph" not in text and "perif" not in text else not re.search(r"\b(sin|no|without) (\w+ ){0,2}peri(f|ph)", text)
    return (int(levels.pop()) if len(levels) == 1 else None), peri


def key(name, args):
    """What counts as 'the same thing': the tool or, in a shell, the script that runs or the exact command."""
    if name in ("Bash", "PowerShell"):
        cmd = str(args.get("command", ""))
        ran = RUNS.findall(cmd)
        return "script " + ran[0] if ran else "command " + " ".join(cmd.split())
    return name if name.startswith("mcp__") and not NEVER_BLOCK.search(name) else None


def generates(name, args):
    return bool(GENERATES.search(name)) or (name in ("Bash", "PowerShell") and bool(
        re.search(r"(comfy|render|generat|genera)[\w\-]*\.(py|js|ts|ps1|bat|sh)|8188/prompt", str(args.get("command", "")), re.I)))


class Case:
    """An open problem and what has been researched since it started."""

    def __init__(self, when):
        self.since, self.level, self.peri = when, None, False
        self.searches, self.sources, self.agents, self.reports = 0, set(), 0, set()

    def note(self, name, args):
        if name == "WebSearch" or name.endswith("search_docs"): self.searches += 1
        elif name == "WebFetch": self.sources.add(args.get("url"))
        elif name in ("Agent", "Task"):
            if args.get("subagent_type") == "web-fetch":
                self.sources.update(re.findall(r"https?://[^\s\"'<>)\]]+", str(args.get("prompt", ""))) or ["agent"])
            else: self.agents += 1
        elif name == "Read" and GUIDE.search(str(args.get("file_path", ""))): self.sources.add(args["file_path"])
        elif name == "Skill" and "research-levels" not in str(args.get("skill")): self.sources.add("skill " + str(args.get("skill")))
        elif re.search(r"get_doc$|get_page_text$", name): self.sources.add(name + json.dumps(args))
        self.reports.update(re.findall(r"reports[\\/]+([\w\-. ]+?\.md)", json.dumps(args, ensure_ascii=False)))

    def hear(self, text):
        level, peri = choice(text)
        if level is not None: self.level = level
        if peri is not None: self.peri = peri


def lines(path, pattern):
    with open(path, "rb") as f:
        f.seek(max(0, os.path.getsize(path) - TAIL))
        data = f.read().decode("utf-8", "replace")
    strict = bool(re.search(r'"kind": ?"human"', data))  # newer versions label who wrote each message
    for line in data.splitlines():
        if not re.search(pattern, line): continue
        try: d = json.loads(line)
        except ValueError: continue
        if not isinstance(d, dict) or not isinstance(d.get("message"), dict): continue
        content = d["message"].get("content")
        said = None
        if strict: human = (d.get("origin") or {}).get("kind") == "human"
        else: human = d.get("type") == "user" and not (d.get("isMeta") or d.get("isCompactSummary") or d.get("isSidechain"))
        if human:
            said = content if isinstance(content, str) else " ".join(c.get("text", "") for c in content or [] if isinstance(c, dict) and c.get("type") == "text")
            if not strict and said.lstrip().startswith("<"): said = None
        yield d, [c for c in content if isinstance(c, dict)] if isinstance(content, list) else [], said or None


def open_cases(path, cfg):
    fails, cases, uses, seen, generated = {}, {}, {}, set(), False
    for d, parts, said in lines(path, r'"tool_use"|"tool_result"|"type": ?"user"|"kind": ?"human"'):
        when = d.get("timestamp") or ""
        if said and d.get("uuid") not in seen:
            seen.add(d.get("uuid"))
            if generated and COMPLAINT.search(plain(said)): cases["complaint"] = Case(when)
            for c in cases.values(): c.hear(said)
        for p in parts:
            if p.get("type") == "tool_use" and p.get("id") not in seen:
                seen.add(p.get("id"))
                uses[p.get("id")] = (p.get("name", ""), p.get("input") or {})
            elif p.get("type") == "tool_result" and p.get("tool_use_id") in uses:
                name, args = uses.pop(p["tool_use_id"])
                k, text = key(name, args), json.dumps(p.get("content"), ensure_ascii=False)
                if p.get("is_error"):
                    if k and not NOT_A_FAILURE.search(text):
                        if k in cases and not missing(cases[k], k, cfg):
                            del cases[k]
                            fails[k] = 0
                        fails[k] = fails.get(k, 0) + 1
                        if fails[k] == cfg["failures_to_block"]: cases[k] = Case(when)
                    continue
                if name == "AskUserQuestion":
                    answer = " ".join(re.findall(r'=\\?"(.*?)\\?"', text))
                    answer = re.sub(r"^\s*([0-5])\b", r"level \1", answer)
                    for c in cases.values(): c.hear(answer)
                for c in cases.values(): c.note(name, args)
                if k:
                    fails.pop(k, None)
                    cases.pop(k, None)
                if generates(name, args):
                    generated = True
                    cases.pop("complaint", None)
    return cases


def items(text): return len(re.findall(r"^\s*(?:[-*] |\d+\.|\|(?! ?[-:]))", text, re.M))


ASK = "the user has to choose the level"


def missing(case, k, cfg):
    """What is still missing to release the brake; empty when it is done."""
    level = case.level
    if level is None and re.match("script|command", k) and not re.search(cfg["ask_level_for_scripts"], k, re.I): level = 1
    if level is None: return [ASK]
    if level == 0: return []
    need, peri, out = cfg["levels"][str(level)], cfg["peripheral"], []
    searches = need["searches"] + (peri["extra_searches"] if case.peri else 0)
    for have, want, what in ((case.searches, searches, "web searches"), (len(case.sources), need["sources"], "pages or guides opened"), (case.agents, need["agents"], "agents")):
        if have < want: out.append(f"{what}: {have} of {want}")
    if level == 1 and not case.peri: return out
    since = datetime.datetime.fromisoformat(case.since.replace("Z", "+00:00")).timestamp() if case.since else 0
    texts = [f.read_text("utf-8", "replace") for f in (REPORTS / r for r in case.reports) if f.is_file() and f.stat().st_mtime >= since - 2]
    if not texts: return out + [f"the report in {REPORTS.as_posix()}/"]
    text = max(texts, key=len)
    found = {t.strip().lower(): body for t, body in re.findall(r"^## (.+?)\s*\n(.*?)(?=^## |\Z)", text, re.S | re.M)}
    def section(s): return next((found[n.lower()] for n in SECTIONS[s] if n.lower() in found), "")
    links = len(set(re.findall(r"https?://[^\s\"'<>)\]|]+", text)))
    if links < need["links"]: out.append(f"links in the report: {links} of {need['links']}")
    wanted = ["cause", "others", "options", "change"] + (["tools"] if level >= 3 else []) + (["study"] if level == 5 else []) + (["around"] if case.peri else [])
    out += [f"section '## {SECTIONS[s][0]}'" for s in wanted if len(section(s).strip()) < 40]
    if items(section("cause")) < 3: out.append("three possible causes in 'Cause', each with the test that rules it out or confirms it")
    if not all(re.search(rf"^\W*(?:{w})\W*:", section("change"), re.M | re.I) for w in ("Before|Antes", "Now|Ahora")):
        out.append("lines 'Before:' and 'Now:' in 'What I will change', with a different method and not just other numbers")
    if case.peri and items(section("around")) < peri["options"]: out.append(f"{peri['options']} new options in 'Around the problem'")
    return out


def edits(path, file, this):
    def norm(x): return os.path.normcase(os.path.normpath(str(x)))
    ids = set()
    for _, parts, said in lines(path, r'"name": ?"(Edit|Write)"|"type": ?"user"|"kind": ?"human"'):
        if said: ids = set()
        ids.update(p.get("id") for p in parts if p.get("type") == "tool_use" and p.get("name") in ("Edit", "Write")
                   and norm((p.get("input") or {}).get("file_path")) == norm(file))
    return len(ids | {this})


HOW = ("Use the obey-stop-learn:research-levels skill and ask the user (AskUserQuestion, in their language) how deep to research, level 1 to 5, "
       "and whether to add the peripheral search, with your recommendation. Do not choose for them.")


def main():
    d = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    event, cfg = d.get("hook_event_name"), config()
    name, args = d.get("tool_name", ""), d.get("tool_input") or {}
    out = None
    if event == "UserPromptSubmit":
        if COMPLAINT.search(plain(str(d.get("prompt", "")))):
            out = {"additionalContext": MARK + "the user seems to say that a result came out wrong. If so, it counts as a failure: do not try again yet. " + HOW +
                   " This also applies when the attempt is a prompt the user pastes elsewhere by hand."}
    elif event == "PostToolUse":
        n, warn = edits(d["transcript_path"], args.get("file_path"), d.get("tool_use_id") or "this"), cfg["edits_to_warn"]
        if n >= warn and (n - warn) % 3 == 0:
            out = {"additionalContext": MARK + f"you edited this file {n} times in the same request. If something is not working you are going in circles: stop, reread the request, "
                   "write three possible causes and change the method, or ask the user how deep to research. If these are different parts of a long job, carry on."}
    else:
        k = key(name, args)
        if not k: return
        if event == "PostToolUseFailure":
            if not NOT_A_FAILURE.search(str(d.get("error", ""))):
                out = {"additionalContext": MARK + "this failed. Before retrying, find the cause in the error, think of three possible causes and rule them out with tests, "
                       f"and change something concrete. After {cfg['failures_to_block']} failures in a row it is blocked until you research."}
        elif event == "PreToolUse":
            cases = open_cases(d["transcript_path"], cfg)
            case, why = cases.get(k), f"'{k[:80]}' failed {cfg['failures_to_block']} times in a row"
            if not case and generates(name, args): case, k, why = cases.get("complaint"), "complaint", "the user said the result came out wrong"
            left = missing(case, k, cfg) if case else []
            if left:
                todo = HOW if left == [ASK] else (f"Research level {case.level or 1}" + (" with peripheral search" if case.peri else "") + ". Missing: " + "; ".join(left) +
                    ". When done, tell the user which causes you ruled out, what you found and which different method you will use, before retrying.")
                out = {"permissionDecision": "deny", "permissionDecisionReason": MARK + why + ". Stop. " + todo}
    if out: print(json.dumps({"hookSpecificOutput": {"hookEventName": event, **out}}))


if __name__ == "__main__":
    try: main()
    except Exception as error: print("obey-stop-learn:", type(error).__name__, error, file=sys.stderr)
