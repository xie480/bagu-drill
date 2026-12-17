"""场后维护只接受可追溯的版本、来源和校准检查。"""

import catalog as c
from calibration import samples
from progress import summary
from session import session_for, CLOSED
from storage import fields, now, require


def plan(store, q):
    """列出全栈关键来源及关联点、版本和复验样本，供 Agent 核对。"""
    session = session_for(store, q, False)
    require(session["status"] == CLOSED, "结束后才能维护")
    key = session["key"]
    points = c.current(store, key)
    links = {}
    for pid, p in points.items():
        for source in p["refs"].values():
            row = links.setdefault(
                source["url"],
                dict(locator=source["locator"], points=[], type=source["type"]),
            )
            row["points"].append(pid)
    return dict(
        stack=session["config"]["stack"],
        version=session["config"]["version"],
        links=links,
        samples={pid: samples(store, key, pid) for pid in points},
        policy=store.get("policy", key, {}),
        task=store.get("maintenance", q["sid"]),
    )


def maintain(store, q):
    """断网保留待办；核验齐备后原子发布局部更新与本次影响。"""
    todo = plan(store, q)
    sid = q["sid"]
    task = todo["task"]
    require(store.get("state", "finishing") != sid, "请先完成本场补判")
    require(not task["done"], "已完成本场检查")
    if "blocked" in q:
        fields(q, "blocked")
        task.setdefault("interruptions", []).append(dict(at=now(), reason=q["blocked"]))
        store.put("maintenance", sid, task)
        return task
    fields(q, "release", "observed", "difference", "calibration")
    c.public(q["release"])
    checks = q["checks"]
    require(set(checks) == set(todo["links"]), "尚未逐项检查来源")
    affected = set()
    for url, check in checks.items():
        fields(check, "finding")
        ids = check["affected"]
        require(
            isinstance(ids, list) and set(ids) <= set(todo["links"][url]["points"]),
            "变化范围不属于该出处",
        )
        affected.update(ids)
    key = c.scope(todo["stack"], todo["version"])
    before = c.current(store, key)
    if affected:
        b = q["batch"]
        require(
            c.scope(b["stack"], b["version"]) == key
            and {p["id"] for p in b["points"]} == affected,
            "请仅提交本版本受影响范围",
        )
        result = c.ingest(store, q)
        require(set(result["changed"]) == affected, "变化点缺少新依据或冲突标记")
    after = c.current(store, key)
    changed = {
        pid: dict(
            old=before[pid]["snapshot"],
            new=after[pid]["snapshot"],
            retest=before[pid]["epoch"] != after[pid]["epoch"],
        )
        for pid in affected
    }
    task.update(
        done=True,
        finished=now(),
        version=todo["version"],
        observed=q["observed"],
        release=q["release"],
        difference=q["difference"],
        checks=checks,
        changed=changed,
        calibration=q["calibration"],
        rules=todo["policy"],
        profile=summary(store, key),
    )
    store.put("maintenance", sid, task)
    return task
