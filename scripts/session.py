"""开场、选题和单场状态机。所有外部写操作受修订号保护。"""

from collections import Counter
import catalog as cat
from catalog import normalize, question
import grading as g
from progress import project, summary, events, KNOWN, WEAK, resolve
from storage import digest, fields, now, require, uid, revision

FAST = "面试前速过"
STEP = "从浅至深"
HARD = "魔鬼教官"
RETRY = "弱项拷打 & 错题回顾"
MODES = {
    FAST: "优先有明确面经出处的核心题，简短讲解",
    STEP: "按表现调整难度，同等难度优先面经题，模拟题补缺",
    HARD: "只练挑战题，优先真实面经，结合模拟场景",
    RETRY: "只用历史弱项或待复验错题，优先 AI 模拟变式",
}
CONTEXT = ("stack", "version", "scene", "role", "job", "rank")
OPTIONS = (*CONTEXT, "mode", "reply")
MAX_FOLLOW = 100
ACTIVE = "练习中"
CLOSED = "已结束"
INTERVIEW = "真实面经"
SIMULATED = "AI 模拟"


def active(store):
    """读取唯一在练场次，无则返回空。"""
    sid = store.get("state", "active")
    return store.get("session", sid) if sid else None


def panel(store, q):
    """合并编号上下文和本次显式选择，返回面板及缺项。"""
    history = store.get("state", "history", [])
    config = {}
    if "number" in q:
        n = q["number"]
        require(type(n) is int and 1 <= n <= len(history), "岗位编号无效")
        config.update(history[n - 1])
    selected = q.get("select", {})
    require(
        isinstance(selected, dict) and selected.keys() <= set(OPTIONS), "未知配置项"
    )
    if "stack" in selected and selected["stack"] != config.get("stack"):
        config.pop("version", None)
    config.update(selected)
    profiles = []
    for key, points in store.all("catalog").items():
        p = next(iter(points.values()))
        job_count = (
            sum(cat.ready(p, config) for p in points.values())
            if config.get("scene") and config.get("role")
            else None
        )
        profiles.append(
            dict(
                job_count=job_count,
                stack=p["stack"],
                version=p["version"],
                confirmed=store.get("confirmed", key) == digest(points),
                token=digest(points),
                **summary(store, key),
            )
        )
    live = active(store)
    suggested = next(
        (
            p
            for p in profiles
            if p["stack"].casefold() == config.get("stack", "").casefold()
            and ("version" not in config or p["version"] == config["version"])
        ),
        None,
    )
    if profiles and not config.keys() & {"stack", "version"}:
        suggested = next((p for p in profiles if p["top5"] or p["weak"]), profiles[0])
    retry = suggested and (suggested["top5"] or suggested["weak"])
    advice = dict(
        stack=config.get("stack") or (suggested and suggested["stack"]),
        scene=config.get("scene", "校招"),
        mode=config.get("mode", RETRY if retry else STEP),
        reply=config.get("reply", g.FULL),
        reason=suggested["next"]
        if suggested
        else "尚无画像证据，先接入目标栈并建立基线",
    )
    return dict(
        targeted_sessions=True,
        profiles=profiles,
        history={str(i): v for i, v in enumerate(history, 1)},
        selected=config,
        missing=[x for x in OPTIONS if not config.get(x)],
        advice=advice,
        scenes=cat.SCENES,
        modes=MODES,
        replies=g.REPLIES,
        active=live and dict(sid=live["id"], config=live["config"],
                             **({"target_pid": live["target_pid"]} if "target_pid" in live else {})),
        finishing=store.get("state", "finishing"),
        pending=[i for i, v in store.all("maintenance").items() if not v.get("done")],
    )


def start(store, q):
    """核验开场与模式资格，保存独立配置快照。"""
    require(not active(store), "先恢复或明确结束未完成场次")
    require(not store.get("state", "finishing"), "先完成上场收尾补判或登记待复核")
    config = panel(store, q)["selected"]
    fields(config, *OPTIONS)
    require(q.get("confirmed") is True, "请确认本场岗位、职级和版本")
    require(
        config["scene"] in cat.SCENES
        and config["mode"] in MODES
        and config["reply"] in g.REPLIES,
        "场景或模式无效",
    )
    key = cat.scope(config["stack"], config["version"])
    points = cat.current(store, key)
    require(
        points and store.get("confirmed", key) == digest(points),
        "请先接入并确认此版本资料",
    )
    require(
        any(cat.ready(p, config) for p in points.values()), "缺少该岗位和场景的可练资料"
    )
    sid = uid()
    session = dict(
        id=sid,
        key=key,
        config=config,
        at=now(),
        turns=[],
        status=ACTIVE,
        before=summary(store, key),
    )
    if "target_pid" in q:
        fields(q, "target_pid")
        target_pid = q["target_pid"]
        require(target_pid in points and cat.ready(points[target_pid], config),
                "专项考点不在已确认的岗位及版本资料中")
        session["target_pid"] = target_pid
        require(choose(store, session, {}).get("candidate") == target_pid,
                "专项考点不符合当前模式，请调整范围或模式")
    elif config["mode"] == RETRY:
        require(
            choose(store, session, {}).get("candidate"), "暂无可复验记录，请改选模式"
        )
    history = store.get("state", "history", [])
    context = {k: config[k] for k in CONTEXT}
    if context not in history:
        store.put("state", "history", history + [context])
    store.put("session", sid, session)
    store.put("state", "active", sid)
    result = dict(sid=sid, config=config)
    if "target_pid" in session:
        result["target_pid"] = session["target_pid"]
    return result


def session_for(store, q, live=True):
    """检查场次归属和开闭状态，拒绝用其他窗口的配置覆盖快照。"""
    session = store.get("session", q["sid"])
    require(session and (not live or session["status"] == ACTIVE), "场次不存在或已结束")
    require(
        not set(q).intersection((*OPTIONS, "select", "config", "target_pid")),
        "配置已锁定，请结束后另开",
    )
    return session


def last(store, session):
    """读取末题，空场次返回空。"""
    return store.get("turn", session["turns"][-1]) if session["turns"] else None


def choose(store, session, q):
    """从合格集合按模式、作答表现和重复度排序，返回一个拟题目标。"""
    key = session["key"]
    cfg = session["config"]
    mode = cfg["mode"]
    rows = project(store, key)
    retired = store.get("retired", key, {})
    history = events(store, key)
    asked = {t["original"] for t in history}
    recent = Counter()
    previous = {}
    local = set()
    target = 0
    scope = session.get("target_pid")
    require(not scope or not q.get("retest") or q["retest"] == scope,
            "复验考点不能超出专项范围")
    for t in history:
        pid, _ = resolve(t, retired)
        recent[pid] += 1
        previous[pid] = t
        if t["sid"] == session["id"]:
            local.add(pid)
            if t["grades"]:
                grade = t["grades"][-1]
                if grade.get("independent"):
                    target = max(
                        0,
                        min(
                            len(cat.LEVELS) - 1,
                            target
                            + {g.RIGHT: 1, g.PART: 0, g.WRONG: -1}[grade["category"]],
                        ),
                    )
    eligible = []
    rejected = Counter()
    core = []
    points = cat.current(store, key)
    require(
        store.get("confirmed", key) == digest(points), "资料已更新，需重新完成补充确认"
    )
    for pid, p in points.items():
        if scope and pid != scope:
            rejected["不在专项范围"] += 1
            continue
        row = rows[pid]
        if not cat.ready(p, cfg):
            rejected["来源、岗位或版本"] += 1
            continue
        if p["core"]:
            core.append(pid)
        weak = row["status"] == WEAK or row["open"]
        reason = None
        if row["status"] == KNOWN and (pid in local or (q.get("retest") != pid and scope != pid)):
            reason = "已掌握"
        elif mode == RETRY and not weak:
            reason = "非弱项或错题"
        elif mode == HARD and p["level"] != cat.LEVELS[-1]:
            reason = "缺少挑战条件"
        elif pid in local and not q.get("variants"):
            reason = "本场已问，需新变式"
        elif q.get("retest") and q["retest"] != pid:
            reason = "非指定复测点"
        if reason:
            rejected[reason] += 1
            continue
        level = cat.LEVELS.index(p["level"])
        count = len(cat.matches(p, cfg))
        # 已见过的原题不能靠来源优势挤掉新题。错题复验优先独立构造变式。
        available = []
        if mode != RETRY:
            available = [
                text
                for text in cat.interviews(p, cfg)
                if digest(normalize(text)) not in asked
            ]
        primary = {
            FAST: (not p["core"], not available, -count),
            STEP: (abs(level - target), not available),
            HARD: (not available, not weak),
            RETRY: (not row["open"], -len(row["open"])),
        }[mode]
        rank = (pid in local, *primary, recent[pid], not weak, -count, pid)
        eligible.append((rank, pid, available))
    result = dict(
        excluded=dict(rejected),
        suggest=bool(core) and all(rows[i]["tested"] for i in core),
        gaps=[
            i for i, p in points.items()
            if (not scope or i == scope) and cat.ready(p, cfg) and not rows[i]["tested"]
        ],
    )
    if result["suggest"]:
        result["profile"] = summary(store, key)
    if not eligible:
        return dict(
            result,
            candidate=None,
            message="无合格题。可补资料、另开或结束复盘，等待用户决定",
        )
    _, pid, available = min(eligible)
    p = points[pid]
    prior = previous.get(pid)
    sim = p.get("simulation")
    example = None
    if (
        sim
        and mode != RETRY
        and sim["role"] == cfg["role"]
        and cfg["scene"] in sim["scenes"]
        and digest(normalize(sim["question"])) not in asked
    ):
        example = sim["question"]
    return dict(
        result,
        candidate=pid,
        goal=p["goal"],
        condition=p["condition"],
        level=p["level"],
        support=sorted(cat.matches(p, cfg)),
        interview_questions=available,
        simulation_question=example,
        previous=prior and prior["question"],
        snapshot=p["snapshot"],
    )


def candidate(store, q):
    """仅在无待答或待判题时提供出题目标。"""
    session = session_for(store, q)
    turn = last(store, session)
    require(not turn or turn["grades"] or turn.get("skipped"), "请先处理当前题")
    return choose(store, session, q)


def ask(store, q):
    """重验选题资格并在展示之前冻结题干、判据和相似关系。"""
    pick = candidate(store, q)
    pid = q["pid"]
    require(
        pid and pick["candidate"] == pid and pick["snapshot"] == q["snapshot"],
        "请按最新合格考查点拟题",
    )
    session = session_for(store, q)
    key = session["key"]
    p = cat.current(store, key)[pid]
    text = q["question"]
    question(text, p)
    require("source" not in q, "来源由题干和已核验资料确定，请勿指定来源")
    # 去重会忽略标点和运算符，不能用同样的规则给不同 SQL 或场景署名。
    links = cat.interviews(p, session["config"]).get(text)
    source = dict(type=INTERVIEW, links=links) if links else dict(type=SIMULATED)
    original = digest(normalize(text))
    retired = store.get("retired", key, {})
    prior = None
    for prev in events(store, key):
        # A→B→A 仍是原题，不能仅和最后一题比较。
        if session["config"]["mode"] == RETRY:
            require(prev["original"] != original, "复验请使用不同的变式")
        if prev["sid"] == session["id"]:
            require(prev["original"] != original, "本场原题不能重复")
        if resolve(prev, retired)[0] == pid:
            prior = prev
    variant = bool(prior and prior["original"] != original)
    if prior and (session["config"]["mode"] == RETRY or prior["sid"] == session["id"]):
        require(variant, "请使用不同的变式")
    independent = variant and q.get("independent") is True
    if variant:
        fields(q, "difference")
    tid = uid()
    turn = dict(
        id=tid,
        sid=session["id"],
        key=key,
        pid=pid,
        seq=revision(store.db) + 1,
        question=text,
        source=source,
        original=original,
        version=digest([original, p["snapshot"]]),
        material=p,
        variant=variant,
        independent=independent,
        difference=q.get("difference"),
        parent=prior and prior["id"],
        rule=store.get("policy", key, {}).get(pid),
        answers=[],
        grades=[],
        at=now(),
    )
    store.put("turn", tid, turn)
    session["turns"].append(tid)
    store.put("session", session["id"], session)
    return dict(tid=tid, question=text, condition=p["condition"], source=source)


def unfinished(store, q, live=True):
    """定位最后一题的未完成位置，阻止重复写入。"""
    t = last(store, session_for(store, q, live))
    require(
        t and t["id"] == q["tid"] and not t["grades"] and not t.get("skipped"),
        "题次已完成或标识不符",
    )
    return t


def answer(store, q):
    """按主答或追答槽位保存原文，跳过时显式标记。"""
    t = unfinished(store, q)
    slot = int("follow" in t)
    require(
        type(q["slot"]) is int and q["slot"] == slot == len(t["answers"]),
        "答题位置已变化",
    )
    if q.get("skip") is True:
        require("text" not in q, "跳过与保存原答不能同时提交")
        require(not slot, "追问未答请按主答判定")
        t["skipped"] = True
    else:
        fields(q, "text")
        t["answers"].append(q["text"])
    store.put("turn", t["id"], t)
    return {"saved": True}


def main_source(turn):
    """读取题次 turn 冻结的出处，旧版自行拟题无来源记录时按模拟题展示。"""
    return turn.get("source", dict(type=SIMULATED))


def evidence(store, q):
    """只在已有原答后向评判流程返回原题快照。"""
    t = store.get("turn", q["tid"])
    require(t and t["sid"] == q["sid"] and t["answers"], "尚无原答")
    return dict(t, source=main_source(t))


def follow(store, q):
    """仅在主答后登记一次指向单个要点的短追问。"""
    t = unfinished(store, q)
    require(t["answers"] and "follow" not in t, "没有追问额度")
    require(
        type(q["index"]) is int and 0 <= q["index"] < len(t["material"]["rubric"]),
        "未知要点",
    )
    question(q["text"], t["material"])
    require(
        len(q["text"]) <= MAX_FOLLOW
        and normalize(q["text"]) != normalize(t["question"]),
        "追问请聚焦缺失信息",
    )
    t.update(follow=q["text"], focus=q["index"])
    store.put("turn", t["id"], t)
    return {"question": t["follow"]}


def grade(store, q):
    """只提交一个有效结论，已收尾场次允许补判已存原答。"""
    t = unfinished(store, q, False)
    require(t["answers"], "未答不能判错")
    session = session_for(store, q, False)
    if "follow" in t and len(t["answers"]) == 1 and session["status"] == ACTIVE:
        require(q.get("skip_follow") is True, "正在等待追答")
    p = cat.current(store, t["key"]).get(t["pid"])
    result = g.validate(t, q["grade"])
    if not p or p["epoch"] != t["material"]["epoch"]:
        result = dict(
            pending=True, reason="题目依据已经变化", at=now(), original=result
        )
    t["grades"].append(result)
    store.put("turn", t["id"], t)
    if session["status"] == CLOSED:
        session["after"] = summary(store, t["key"])
        store.put("session", t["sid"], session)
        store.put("state", "finishing", None)
    return g.feedback(t, session["config"]["reply"])


def resume(store, q):
    """恢复同一题次，保留追问额度并按模式补显上次反馈。"""
    session = session_for(store, q, False)
    t = last(store, session)
    result = dict(config=session["config"], status=session["status"], sid=session["id"])
    if "target_pid" in session:
        result["target_pid"] = session["target_pid"]
    if not t:
        return dict(result, stage="选题" if session["status"] == ACTIVE else "复盘")
    result["tid"] = t["id"]
    if (
        t["answers"]
        and not t["grades"]
        and (session["status"] == CLOSED or len(t["answers"]) > int("follow" in t))
    ):
        return dict(
            result,
            stage="待判",
            can_follow="follow" not in t and session["status"] == ACTIVE,
        )
    if session["status"] == CLOSED:
        return dict(result, stage="复盘")
    if t["grades"] or t.get("skipped"):
        return dict(
            result,
            stage="选题",
            feedback=g.feedback(t, session["config"]["reply"]) if t["grades"] else {},
        )
    if "follow" not in t:
        result["source"] = main_source(t)
    return dict(
        result,
        stage="待答",
        slot=len(t["answers"]),
        question=t.get("follow", t["question"]),
        condition=t["material"]["condition"],
    )


def end(store, q):
    """保存明确结束意图，可同时提交最后一句作答，创建场后待办。"""
    session = session_for(store, q)
    if "text" in q:
        answer(store, q)
    session.update(status=CLOSED, ended=now(), after=summary(store, session["key"]))
    store.put("session", session["id"], session)
    store.put("state", "active", None)
    store.put("maintenance", session["id"], dict(done=False, at=now()))
    result = resume(store, q)
    if result["stage"] == "待判":
        store.put("state", "finishing", session["id"])
    return result


def recap(store, q):
    """按题序恢复已结束场次，单列未答及待复核项。"""
    session = session_for(store, q, False)
    require(session["status"] == CLOSED, "需明确结束后才能复盘")
    turns = [store.get("turn", i) for i in session["turns"]]
    missing = []
    pending = []
    for i, t in enumerate(turns, 1):
        t["source"] = main_source(t)
        if not t["answers"]:
            missing.append([i, "主问"])
        if "follow" in t and len(t["answers"]) < 2:
            missing.append([i, "追问"])
        if t["answers"] and (not t["grades"] or t["grades"][-1].get("pending")):
            pending.append(i)
    return dict(
        session=session,
        turns=turns,
        unanswered=missing,
        pending=pending,
        current=summary(store, session["key"]),
        maintenance=store.get("maintenance", q["sid"]),
    )
