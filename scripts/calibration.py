"""基于可追溯对照样本发布规则，不提供无样本改参入口。"""

import math
from catalog import scope, current
from grading import RIGHT, WRONG, PART, validate
from progress import project, events, resolve
from storage import fields, require, uid, now


def positive(value, zero=False):
    """验证有限非负数，默认排除零。"""
    require(
        type(value) in (float, int)
        and math.isfinite(value)
        and (value >= 0 if zero else value > 0),
        "参数数值无效",
    )


def samples(store, key, pid):
    """仅列出当前技术口径、已收尾且无争议的独立作答。"""
    p = current(store, key)[pid]
    retired = store.get("retired", key, {})
    rows = {}
    for t in events(store, key):
        if resolve(t, retired) != (pid, p["epoch"]) or not t["grades"]:
            continue
        grade = t["grades"][-1]
        session = store.get("session", t["sid"])
        if not grade.get("independent") or "ended" not in session:
            continue
        rows[t["id"]] = dict(
            score=grade["score"],
            category=grade["category"],
            reason=grade["reason"],
            at=grade["at"],
            parent=t["parent"],
            variant=t["independent"],
            sid=t["sid"],
            original=t["original"],
        )
    return rows


def calibrate(store, q):
    """按范围核验对照样本并保存规则前后值及画像回放差异。"""
    fields(q, "stack", "version", "pid", "reason", "comparison", "review")
    key = scope(q["stack"], q["version"])
    pid = q["pid"]
    p = current(store, key)[pid]
    source = samples(store, key, pid)
    ids = q["samples"]
    require(
        isinstance(ids, list)
        and ids
        and len(ids) == len(set(ids))
        and set(ids) <= source.keys(),
        "需要当前范围有效原答",
    )
    subset = {i: source[i] for i in ids}
    require(q.get("verified_real") is True, "需核对真实作答及评分理由")
    require(
        any(
            v["variant"]
            and any(
                u["sid"] != v["sid"]
                and u["original"] != v["original"]
                and u["at"] < v["at"]
                for u in subset.values()
            )
            for v in subset.values()
        ),
        "缺少后续跨场独立变式对照",
    )
    require(
        any(s["parent"] in subset and not s["variant"] for s in subset.values()),
        "缺少同类重复与原题的折减对照",
    )
    values = q["values"]
    allowed = {"map", "weight", "discount", "master", "weak"}
    require(set(values) == allowed, "缺少规则参数")
    positive(values["weight"])
    positive(values["discount"], True)
    require(values["discount"] < 1, "重复折减必须小于一")
    require(isinstance(values["map"], dict) and values["map"], "缺少分数映射")
    categories = set()
    for score, m in values["map"].items():
        require(
            any(
                str(s["score"]) == score and s["category"] == m["category"]
                for s in subset.values()
            ),
            "映射缺乏对应分数和要点样本",
        )
        positive(m["pos"], True)
        positive(m["neg"], True)
        cat = m["category"]
        require(
            (cat == RIGHT and m["pos"] and not m["neg"])
            or (cat == WRONG and m["neg"] and not m["pos"])
            or (cat == PART and m["pos"] + m["neg"] > 0),
            "证据方向与类别不一致",
        )
        categories.add(cat)
    for field, cat in (("master", RIGHT), ("weak", WRONG)):
        if values[field] is not None:
            positive(values[field])
            require(cat in categories, "阈值缺少相应方向样本")
    policy = store.get("policy", key, {})
    previous = policy.get(pid)
    old = previous and store.get("rule", previous)
    require(
        previous == q["previous"]
        and (not old or old["values"] != values or old["epoch"] != p["epoch"]),
        "旧规则不匹配或未变化",
    )
    fields(q["basis"], *allowed)
    before = project(store, key)[pid]
    rule = dict(
        id=uid(),
        pid=pid,
        key=key,
        stack=q["stack"],
        version=q["version"],
        epoch=p["epoch"],
        at=now(),
        samples=subset,
        previous=previous,
        old=old and old["values"],
        values=values,
        reason=q["reason"],
        comparison=q["comparison"],
        review=q["review"],
        basis=q["basis"],
        before=before,
        retroactive=True,
    )
    store.put("rule", rule["id"], rule)
    policy[pid] = rule["id"]
    store.put("policy", key, policy)
    rule["after"] = project(store, key)[pid]
    store.put("rule", rule["id"], rule)
    return rule


def review(store, q):
    """追加争议、纠正或排除决定；失效的校准样本不能继续支撑规则。"""
    fields(q, "reason")
    turn = store.get("turn", q["tid"])
    require(turn and turn["sid"] == q["sid"] and turn["grades"], "没有对应原判")
    grades = turn["grades"]
    if q["action"] == "dispute":
        require(not grades[-1].get("pending"), "已经隔离")
        decision = dict(pending=True, reason=q["reason"], at=now())
    else:
        require(grades[-1].get("pending"), "请先记录争议")
        if q.get("exclude") is True:
            decision = dict(excluded=True, reason=q["reason"], at=now())
        else:
            decision = validate(turn, q["grade"])
            decision["review"] = q["reason"]
    grades.append(decision)
    store.put("turn", turn["id"], turn)
    key = turn["key"]
    policy = store.get("policy", key, {})
    withdrawn = []
    for pid, rid in list(policy.items()):
        if turn["id"] in store.get("rule", rid)["samples"]:
            withdrawn.append(policy.pop(pid))
            store.put(
                "withdrawal", rid, dict(reason=q["reason"], tid=turn["id"], at=now())
            )
    store.put("policy", key, policy)
    return dict(withdrawn=withdrawn, profile=project(store, key))


def repeat(store, q):
    """追加讲解后复述，永不替换原答或改变独立贡献。"""
    fields(q, "text")
    t = store.get("turn", q["tid"])
    require(t and t["sid"] == q["sid"] and t["grades"], "请关联已判题次")
    t.setdefault("echoes", []).append(dict(text=q["text"], at=now()))
    store.put("turn", t["id"], t)
    return {"saved": True}
