"""唯一命令行入口，UTF-8 JSON 经标准输入输出传递。"""

import json
import sqlite3
import sys

import calibration as cal
import catalog as c
import maintenance
import progress
import session as x
import storage as s

RESOURCES = c.RESOURCES


def seed(store, q):
    """从安装包内选择指定公开资料，拒绝任意路径与覆盖已更新范围。"""
    names = {p.stem: p for p in RESOURCES.glob("*.json")}
    s.require(q["name"] in names, "未知初始化包")
    batch = json.loads(names[q["name"]].read_text(encoding="utf8"))
    key = c.scope(batch["stack"], batch["version"])
    points = c.current(store, key)
    if q.get("missing_only") is True:
        # 升级只补空位。已退役的考点不能因安装新版而重新上线。
        retired = store.get("retired", key, {})
        batch["points"] = [
            p
            for p in batch["points"]
            if p["id"] not in points and p["id"] not in retired
        ]
        if not batch["points"]:
            return dict(changed=[], token=s.digest(points), **c.coverage(points))
    else:
        s.require(not points, "此范围已有资料，请先查看 catalog 并按需增量接入")
    return c.ingest(store, dict(batch=batch))


def catalog(store, q):
    """返回使用范围、来源和确认指纹，按需读取单个考点的完整依据。"""
    key = c.scope(q["stack"], q["version"])
    points = c.current(store, key)
    if "pid" in q:
        return points[q["pid"]]
    return dict(
        token=s.digest(points),
        confirmed=store.get("confirmed", key) == s.digest(points),
        **c.coverage(points, q.get("filter")),
    )


def profile(store, q):
    """提供范围统计及可选的单点下钻。"""
    key = c.scope(q["stack"], q["version"])
    if "pid" in q:
        row = progress.project(store, key)[q["pid"]]
        links = []
        latest = None
        for tid in row["history"]:
            t = store.get("turn", tid)
            link = dict(tid=tid, sid=t["sid"])
            links.append(link)
            grade = t["grades"][-1]
            latest = dict(
                link,
                at=grade["at"],
                score=grade["score"],
                category=grade["category"],
                reason=grade["reason"],
            )
        return dict(row, links=links, latest=latest)
    return progress.summary(store, key)


def sessions(store, q):
    """列出历史场次和题数，不直接返回用户原答或岗位详情。"""
    rows = [
        dict(
            sid=i,
            at=v["at"],
            status=v["status"],
            stack=v["config"]["stack"],
            version=v["config"]["version"],
            count=len(v["turns"]),
        )
        for i, v in store.all("session").items()
    ]
    return sorted(rows, key=lambda row: row["at"], reverse=True)


def material(store, q):
    """按快照指纹回查资料及上个版本，不替换当前资料。"""
    value = store.get("material", q["snapshot"])
    s.require(value, "未找到资料快照")
    return value


def pending(store, q):
    """列出待复核引用，不暴露其他原答。"""
    return [
        dict(tid=i, sid=t["sid"], pid=t["pid"], reason=t["grades"][-1]["reason"])
        for i, t in store.all("turn").items()
        if t["grades"] and t["grades"][-1].get("pending")
    ]


def audit(store, q):
    """按规则标识查变更和撤回记录，或查当前范围的版本索引。"""
    if "rule" in q:
        return dict(
            rule=store.get("rule", q["rule"]),
            withdrawal=store.get("withdrawal", q["rule"]),
        )
    key = c.scope(q["stack"], q["version"])
    return dict(
        active=store.get("policy", key, {}),
        versions=[i for i, r in store.all("rule").items() if r["key"] == key],
    )


READ = {
    "material": material,
    "sessions": sessions,
    "panel": x.panel,
    "catalog": catalog,
    "profile": profile,
    "resume": x.resume,
    "candidate": x.candidate,
    "evidence": x.evidence,
    "recap": x.recap,
    "pending": pending,
    "audit": audit,
    "plan": maintenance.plan,
}
WRITE = {
    "seed": seed,
    "ingest": c.ingest,
    "confirm": c.confirm,
    "reorganize": c.reorganize,
    "start": x.start,
    "ask": x.ask,
    "answer": x.answer,
    "follow": x.follow,
    "grade": x.grade,
    "end": x.end,
    "dispute": cal.review,
    "review": cal.review,
    "repeat": cal.repeat,
    "calibrate": cal.calibrate,
    "maintain": maintenance.maintain,
}


def execute(q):
    """分派白名单请求，读操作返回当前修订号和下个可用操作标识。"""
    s.fields(q, "action")
    action = q["action"]
    if action == "restore":
        return s.restore(q["name"], q.get("confirm"))
    with s.connect(action == "init") as db:
        store = s.Store(db)
        if action in WRITE:
            result = store.apply(q, WRITE[action])
        else:
            if action in READ:
                data = READ[action](store, q)
            elif action in {"init", "doctor"}:
                data = dict(
                    schema=s.inspect(db),
                    last=db.execute(
                        "SELECT action,at FROM receipts ORDER BY seq DESC LIMIT 1"
                    ).fetchone(),
                    packs=sorted(p.stem for p in RESOURCES.glob("*.json")),
                )
            elif action == "backup":
                data = {"name": s.backup(db, s.location())}
            else:
                raise s.Invalid("未知操作")
            result = dict(rev=s.revision(db), data=data)
        return dict(result, next=s.uid())


def storage_error(exc):
    """把存储异常映射为明确阶段，避免将权限拒绝误报成数据库损坏。"""
    if isinstance(exc, s.StorageFailure):
        if exc.category == s.STORAGE_PERMISSION:
            return (
                f"当前会话无权访问本地用户库（阶段：{exc.stage}，错误码：{exc.code}）。"
                "请通过 Codex 当前会话的权限设置授权用户库目录后重试；保留原库，不要执行 init 或切换到空库。"
            )
        return (
            f"无法打开本地用户库（阶段：{exc.stage}，错误码：{exc.code}），"
            "请核对用户库路径、文件是否存在及当前会话权限；保留原库，不要将此错误当作数据库损坏。"
        )

    code = getattr(exc, "sqlite_errorname", None) or getattr(exc, "errno", None)
    if code in {"SQLITE_CORRUPT", "SQLITE_NOTADB"}:
        return f"SQLite 报告数据库格式或完整性异常（{code}）。请保留原库并核对备份。"
    if code in {"SQLITE_BUSY", "SQLITE_LOCKED"}:
        return "用户库正被其他操作占用，当前请求未完成；等待操作结束后回读进度再重试。"
    if code == "SQLITE_CANTOPEN":
        return "SQLite 无法打开本地用户库，可能是目录或会话权限问题。请保留原库，不要初始化空库。"
    if isinstance(exc, PermissionError):
        return (
            f"访问本地用户库文件被拒绝（阶段未能定位，错误码：{code}）。"
            "请检查当前 Codex 会话对用户库目录的权限；保留原库，不要执行 init。"
        )
    return (
        f"本地用户库操作失败（阶段未能定位，错误码：{code}）。"
        "请保留原库并回读操作状态后再决定是否重试。"
    )


def main():
    """输出单个 JSON 结果，隐藏私密输入、文件路径和数据库错误详情。"""
    sys.stdin.reconfigure(encoding="utf-8-sig")
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        print(s.encode(execute(json.load(sys.stdin))))
        return 0
    except s.Invalid as exc:
        error = str(exc)
    except (KeyError, ValueError, TypeError, OverflowError, AttributeError):
        error = "请求字段、数值或 JSON 格式有误，请按协议核对"
    except s.StorageFailure as exc:
        error = storage_error(exc)
    except (sqlite3.Error, OSError) as exc:
        error = storage_error(exc)
    print(s.encode(dict(error=error)))
    return 1


if __name__ == "__main__":
    sys.exit(main())
