"""以完整版本快照保存核验材料，按岗位和技术范围计算资格。"""

from datetime import date
from functools import cache
import json
from pathlib import Path
import re
import unicodedata
from urllib.parse import urlsplit
from storage import digest, fields, now, require

SCENES = {"校招": "基础原理、项目判断与广度", "社招": "机制取舍、问题定位与实践"}
TECH = {"官方", "规范", "源码"}
LEVELS = ("基础", "机制", "挑战")
RESOURCES = Path(__file__).resolve().parents[1] / "resources"
INTERVIEW_LABEL = ("company", "department", "position", "round")
MAX_QUESTION_LINKS = 3


def scope(stack, version):
    """由栈名和精确版本生成无歧义的范围键。"""
    return digest([stack.casefold(), version])


def public(url):
    """检查公开引用的格式，拒绝附带凭据或查询参数的 URL。"""
    link = urlsplit(url)
    require(
        link.scheme in {"https", "http"}
        and link.hostname
        and "." in link.hostname
        and not link.query
        and not link.username
        and not link.password
        and "\\" not in url,
        "请提供不含凭据、参数的公开原文链接",
    )


def source_ok(source, version):
    """校验出处、原文定位、独立性与版本，返回是否已核验。"""
    fields(source, "type", "url", "at", "locator")
    public(source["url"])
    require(date.fromisoformat(source["at"]) <= date.today(), "核验日期不能在未来")
    if source["type"] == "面经":
        fields(source, "scene", "role", "origin")
        require(source["scene"] in SCENES, "招聘场景无效")
        public(source["origin"])
    else:
        require(
            source["type"] in TECH and source["version"] == version,
            "技术来源类型或适用版本不符",
        )
    return source.get("checked") is True


def normalize(text):
    """统一题干 text 的大小写、全角符号与空白，返回用于去重的文本。"""
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", text).casefold())


def question(text, p):
    """按考点 p 检查题干 text，多问或直接泄露判据时抛出 Invalid。"""
    require(
        isinstance(text, str)
        and normalize(text)
        and len(re.findall("[?？]", text)) <= 1
        and not re.search(r"_{2,}|[AB][.、]|单选题|判断题|填空题", text),
        "请拟一道自然语言问题",
    )
    require(
        not any(normalize(r["claim"]) in normalize(text) for r in p["rubric"]),
        "题干包含判分结论",
    )


def prepare(batch, p):
    """解析逐点引用，保留待核验缺口并计算技术和岗位证据。"""
    fields(p, "id", "area", "goal", "condition")
    require(p["id"].strip() == p["id"] and "/" not in p["id"], "考查点标识无效")
    require(
        isinstance(p["jobs"], list) and isinstance(p["rubric"], list), "依据应为列表"
    )
    require(
        isinstance(p["terms"], list)
        and all(isinstance(t, str) and t.strip() for t in p["terms"]),
        "同义表达无效",
    )
    require(p["level"] in LEVELS and type(p["core"]) is bool, "难度或核心标记无效")
    jobs = []
    valid = bool(p["rubric"])
    refs = {}
    for group in ("jobs", "rubric"):
        for item in p[group]:
            fields(item, "ref", "claim")
            name = item["ref"]
            require(name in batch["sources"], "未知来源")
            src = refs[name] = batch["sources"][name]
            checked = source_ok(src, batch["version"]) and item.get("checked") is True
            require(
                (src["type"] == "面经") == (group == "jobs"), "岗位与技术依据不可互换"
            )
            if group == "jobs":
                if "interview" in item:
                    entry = item["interview"]
                    fields(entry, "question", "locator")
                    question(entry["question"], p)
                    for key in INTERVIEW_LABEL:
                        if key in entry:
                            fields(entry, key)
                    require(type(entry.get("checked")) is bool, "请逐题标记核验状态")
                # 转载与原文共用身份，只有可核对的原文能单独放行。
                if checked and src["url"] == src["origin"]:
                    jobs.append(name)
            else:
                valid &= checked
    job_urls = {
        urlsplit(v["url"])._replace(fragment="").geturl()
        for v in refs.values()
        if v["type"] == "面经"
    }
    require(
        all(
            urlsplit(v["url"])._replace(fragment="").geturl() not in job_urls
            for v in refs.values()
            if v["type"] in TECH
        ),
        "相同原文不能同时充当两类依据",
    )
    require(len({r["claim"] for r in p["rubric"]}) == len(p["rubric"]), "评分要点重复")
    fields(batch, "stack", "version")
    point = {
        k: p[k]
        for k in (
            "id",
            "area",
            "goal",
            "level",
            "core",
            "condition",
            "jobs",
            "rubric",
            "terms",
        )
    }
    if "simulation" in p:
        # 模拟问法只能声明面向哪些岗位，不能增加独立面经计数。
        sim = p["simulation"]
        fields(sim, "question", "pitfall", "role")
        question(sim["question"], p)
        require(
            isinstance(sim["scenes"], list)
            and sim["scenes"]
            and set(sim["scenes"]) <= SCENES.keys(),
            "模拟题招聘场景无效",
        )
        point["simulation"] = sim
    if p.get("conflict"):
        point["conflict"] = p["conflict"]
    return dict(
        point,
        refs=refs,
        eligible=sorted(set(jobs)),
        technical=valid and not p.get("conflict"),
        stack=batch["stack"],
        version=batch["version"],
    )


def current(store, key):
    """按范围取有效或候选的最新资料，不返回已退役身份。"""
    return store.get("catalog", key, {})


def matches(p, config=None):
    """按招聘场景和岗位族去重原始记录，返回独立出处集合。"""
    result = set()
    for name in p["eligible"]:
        src = p["refs"][name]
        if not config or (
            src["scene"] == config["scene"] and src["role"] == config["role"]
        ):
            result.add(urlsplit(src["origin"])._replace(fragment="").geturl())
    return result


@cache
def original_pack_jobs():
    """按升级前的完整考点指纹索引随包面经，供旧库只读匹配，不覆盖本地资料。"""
    result = {}
    for path in RESOURCES.glob("*.json"):
        batch = json.loads(path.read_text(encoding="utf8"))
        for raw in batch["points"]:
            if not any("interview" in job for job in raw["jobs"]):
                continue
            point = prepare(batch, raw)
            # 仅扣除新版新增的题目字段，其他依据、版本和适用条件必须完全一致。
            old_jobs = [
                {k: v for k, v in job.items() if k != "interview"}
                for job in point["jobs"]
            ]
            result[digest(dict(point, jobs=old_jobs))] = point["jobs"]
    return result


def interviews(p, config):
    """按考点 p 和场次 config 返回已核实题干到原文链接的映射，按原帖去重。"""
    jobs = p["jobs"]
    if not p.get("previous") and not any("interview" in job for job in jobs):
        jobs = original_pack_jobs().get(p.get("hash"), jobs)
    grouped = {}
    for job in jobs:
        entry = job.get("interview")
        if not entry or not entry["checked"] or job.get("checked") is not True:
            continue
        ref = job["ref"]
        src = p["refs"][ref]
        if ref not in p["eligible"]:
            continue
        if src["role"] != config["role"] or src["scene"] != config["scene"]:
            continue
        links = grouped.setdefault(entry["question"], {})
        origin = urlsplit(src["origin"])._replace(fragment="").geturl()
        label = " · ".join(entry[k] for k in INTERVIEW_LABEL if k in entry)
        links.setdefault(
            origin,
            dict(
                url=src["origin"],
                label=label or src["locator"],
                locator=entry["locator"],
            ),
        )
    return {
        text: list(links.values())[:MAX_QUESTION_LINKS]
        for text, links in grouped.items()
    }


def ready(p, config=None):
    """按岗位和场景判断能否使用已核实技术判据或对应面经。"""
    sim = p.get("simulation")
    simulated = sim and (
        not config
        or (config["role"] == sim["role"] and config["scene"] in sim["scenes"])
    )
    return bool(p["technical"] and (matches(p, config) or simulated))


def coverage(points, config=None):
    """返回逐点覆盖与待核验缺口，不输出答案。"""
    rows = []
    for p in points.values():
        count = len(matches(p, config))
        rows.append(
            dict(
                id=p["id"],
                area=p["area"],
                goal=p["goal"],
                condition=p["condition"],
                technical=p["technical"],
                relevance="多条独立记录"
                if count > 1
                else "有记录"
                if count
                else "AI 模拟"
                if ready(p, config)
                else "待核验",
                ready=ready(p, config),
                sources={k: v["url"] for k, v in p["refs"].items()},
            )
        )
    return dict(total=len(rows), ready=sum(x["ready"] for x in rows), points=rows)


def withdraw(store, key, pid, reason):
    """撤下已失去技术基础的生效规则，保留原始审计记录。"""
    policy = store.get("policy", key, {})
    if pid in policy:
        store.put("withdrawal", policy.pop(pid), dict(reason=reason, at=now()))
        store.put("policy", key, policy)


def ingest(store, q):
    """原子接入增量批次，内容变化追加快照并撤销旧确认。"""
    b = q["batch"]
    fields(b, "stack", "version")
    key = scope(b["stack"], b["version"])
    points = current(store, key)
    retired = store.get("retired", key, {})
    changed = []
    seen = set()
    require(isinstance(b["points"], list) and b["points"], "请提交考查点")
    for raw in b["points"]:
        p = prepare(b, raw)
        pid = p["id"]
        require(pid not in seen and pid not in retired, "重复或已退役的考查点")
        seen.add(pid)
        old = points.get(pid)
        fingerprint = digest(p)
        if old and fingerprint == old["hash"] and raw.get("invalidate") is not True:
            continue
        require(
            not any(x["goal"] == p["goal"] and i != pid for i, x in points.items()),
            "同一能力请复用标识",
        )
        # 技术主张或条件变更才切断原证据，纯出处更新保留进度。
        reset = old and (
            any(old[k] != p[k] for k in ("condition", "technical", "level"))
            or [r["claim"] for r in old["rubric"]] != [r["claim"] for r in p["rubric"]]
            or raw.get("invalidate") is True
        )
        epoch = old["epoch"] if old and not reset else fingerprint
        if reset:
            fields(raw, "reason")
            withdraw(store, key, pid, raw["reason"])
            epoch = digest([epoch, old["epoch"], now()])
        point = dict(
            p,
            hash=fingerprint,
            epoch=epoch,
            updated=now(),
            reason=raw.get("reason"),
            previous=old and old["snapshot"],
        )
        point["snapshot"] = digest(point)
        store.put("material", point["snapshot"], point)
        points[pid] = point
        changed.append(pid)
    if changed:
        store.put("catalog", key, points)
        store.put("confirmed", key, None)
    return dict(changed=changed, token=digest(points), **coverage(points))


def confirm(store, q):
    """将用户补充完成的确认绑定至可练资料的确切快照。"""
    key = scope(q["stack"], q["version"])
    points = current(store, key)
    require(any(ready(p) for p in points.values()), "没有符合条件的可练资料，不能确认")
    require(
        q.get("complete") is True and q["token"] == digest(points),
        "请先展示最新资料并获得补充确认",
    )
    store.put("confirmed", key, q["token"])
    return {"confirmed": True}


def reorganize(store, q):
    """归并等价身份或拆分为已接入的新点，保留旧题与拆分前证据。"""
    fields(q, "reason", "source")
    key = scope(q["stack"], q["version"])
    points = current(store, key)
    pid = q["source"]
    targets = q["targets"]
    require(
        isinstance(targets, list)
        and targets
        and len(set(targets)) == len(targets)
        and pid in points
        and pid not in targets
        and all(t in points for t in targets),
        "归并拆分需提供现存不同目标",
    )
    old = points.pop(pid)
    if len(targets) == 1:
        target = points[targets[0]]
        require(
            old["condition"] == target["condition"]
            and old["rubric"] == target["rubric"],
            "不同判据不能自动合并证据",
        )
    retired = store.get("retired", key, {})
    withdraw(store, key, pid, q["reason"])
    retired[pid] = dict(
        targets=targets,
        reason=q["reason"],
        snapshot=old["snapshot"],
        at=now(),
        epoch=old["epoch"],
        to=points[targets[0]]["epoch"],
    )
    store.put("retired", key, retired)
    store.put("catalog", key, points)
    store.put("confirmed", key, None)
    return coverage(points)
