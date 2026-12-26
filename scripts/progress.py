"""按栈与版本重建证据投影，原始题次始终保留。"""

from catalog import current, ready
from grading import WRONG, RIGHT, ECHO

UNKNOWN = "未测"
CHECK = "待验证"
WEAK = "薄弱"
KNOWN = "已掌握"


def events(store, key):
    """取同范围题次，按出题顺序返回原始事实。"""
    return sorted(
        (t for t in store.all("turn").values() if t["key"] == key),
        key=lambda t: t["seq"],
    )


def resolve(turn, retired):
    """沿等价合并链追踪身份，跨拆分或版本边界不转移证据。"""
    pid = turn["pid"]
    epoch = turn["material"]["epoch"]
    while pid in retired:
        link = retired[pid]
        if len(link["targets"]) != 1 or epoch != link["epoch"]:
            break
        pid = link["targets"][0]
        epoch = link["to"]
    return pid, epoch


def project(store, key):
    """回放已判题次，按有效规则分别累计正负贡献并重算错题。"""
    points = current(store, key)
    retired = store.get("retired", key, {})
    policy = store.get("policy", key, {})
    rules = {i: store.get("rule", rid) for i, rid in policy.items()}
    seen = {i: set() for i in points}
    rows = {
        i: dict(
            status=UNKNOWN,
            wrong=0,
            open=[],
            tested=False,
            history=[],
            contributions=[],
            positive=0,
            negative=0,
            similar=0,
        )
        for i in points
    }
    for t in events(store, key):
        pid, epoch = resolve(t, retired)
        if pid not in points:
            continue
        row = rows[pid]
        if not t["grades"]:
            continue
        grade = t["grades"][-1]
        if grade.get("pending") or grade.get("excluded"):
            continue
        if epoch != points[pid]["epoch"]:
            if row["status"] == UNKNOWN:
                row["status"] = CHECK
            continue
        row["history"].append(t["id"])
        row["tested"] = True
        row["status"] = CHECK
        # 猜错仍需复验，但不能用猜测推断稳定能力；复述不改变错题。
        if grade["category"] == WRONG and not any(
            part["kind"] == ECHO for part in grade["parts"]
        ):
            row["wrong"] += 1
            row["open"].append(t["id"])
        if not grade["independent"]:
            continue
        if (
            grade["category"] == RIGHT
            and t["variant"]
            and t["independent"]
            and row["open"]
            and t["original"] not in seen[pid]
        ):
            row["resolved"] = t["id"]
            row["open"] = []
        repeated = bool(seen[pid]) and (
            not t["independent"] or t["original"] in seen[pid]
        )
        seen[pid].add(t["original"])
        rule = rules.get(pid)
        if not rule or rule["epoch"] != epoch:
            continue
        values = rule["values"]
        mapped = values["map"].get(str(grade["score"]))
        if not mapped or mapped["category"] != grade["category"]:
            row.setdefault("unmapped", []).append(t["id"])
            continue
        # 只折减同类重复作答，几何衰减使无限换皮的总贡献有界。
        if repeated:
            row["similar"] += 1
        factor = values["discount"] ** row["similar"] if repeated else 1
        weight = values["weight"] * factor
        pos = mapped["pos"] * weight
        neg = mapped["neg"] * weight
        row["positive"] += pos
        row["negative"] += neg
        row["contributions"].append(
            dict(
                tid=t["id"],
                rule=rule["id"],
                score=grade["score"],
                category=mapped["category"],
                similar=t["parent"] if repeated else None,
                factor=factor,
                weight=weight,
                pos=pos,
                neg=neg,
            )
        )
    for pid, row in rows.items():
        if not row["contributions"]:
            continue
        values = rules[pid]["values"]
        strong = values["master"] is not None and row["positive"] >= values["master"]
        weak = values["weak"] is not None and row["negative"] >= values["weak"]
        if strong and weak:
            row["conflict"] = True
        elif strong and not row["open"]:
            row["status"] = KNOWN
        elif weak:
            row["status"] = WEAK
    return rows


def summary(store, key):
    """返回可练范围内去重覆盖、评级、强弱项和待复验前五项。"""
    points = current(store, key)
    rows = project(store, key)
    pool = [i for i, p in points.items() if ready(p)]
    tested = [i for i in pool if rows[i]["tested"]]
    strong = [i for i in pool if rows[i]["status"] == KNOWN]
    weak = [i for i in pool if rows[i]["status"] == WEAK]
    errors = sorted(
        (i for i in pool if rows[i]["open"]), key=lambda i: -len(rows[i]["open"])
    )
    rating = "暂无画像证据"
    if any(r["status"] != UNKNOWN for r in rows.values()):
        rating = (
            WEAK if weak else KNOWN if strong and len(strong) == len(pool) else CHECK
        )
    return dict(
        rating=rating,
        coverage=[len(tested), len(pool)],
        strong=strong,
        weak=weak,
        top5=errors[:5],
        gaps=[i for i in points if i not in tested],
        next="优先复验错题或弱项"
        if errors or weak
        else "补齐未测范围"
        if len(tested) < len(pool)
        else "更换条件独立复验",
    )
