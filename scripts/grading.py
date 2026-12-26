"""题次级语义判定的结构校验与反馈投影。"""

from storage import fields, require, now

FULL = "评分、分析与参考回答"
QUIET = "直接下一题"
BRIEF = "评分与分析"
REPLIES = {
    FULL: "逐项解释命中、遗漏或错误，再示范自然完整的第一人称面试回答",
    QUIET: "只展示下一题，保留内部评分",
    BRIEF: "逐项说明得分点、遗漏或错误和改进表达，不展示面试示范回答",
}
RIGHT = "正确"
PART = "部分掌握"
WRONG = "错误"
CATEGORIES = (WRONG, PART, RIGHT)
NORMAL = "独立"
GUESS = "猜测"
ECHO = "复述"


def score(value):
    """验证原始整数分，拒绝布尔值和越界分数。"""
    require(type(value) is int and 0 <= value <= 5, "评分必须是 0–5 整数")


def validate(turn, grade):
    """逐次检查原文引用、完整判据及汇总，返回带时间的不可变结论。"""
    fields(grade, "reason")
    if grade.get("pending") is True:
        return dict(pending=True, reason=grade["reason"], at=now())
    score(grade["score"])
    require(grade["category"] in CATEGORIES, "缺少证据类别")
    answers = turn["answers"]
    parts = grade["parts"]
    require(
        answers and isinstance(parts, list) and len(parts) == len(answers),
        "每次作答需独立评分",
    )
    size = len(turn["material"]["rubric"])
    hits = set()
    for answer, part in zip(answers, parts):
        score(part["score"])
        fields(part, "reason")
        require(part["kind"] in (NORMAL, GUESS, ECHO), "请标明独立、猜测或复述")
        require(
            isinstance(part["marks"], list) and len(part["marks"]) == size,
            "按原顺序逐要点评价",
        )
        for i, mark in enumerate(part["marks"]):
            fields(mark, "reason")
            require(type(mark["hit"]) is bool, "缺少命中标记")
            if mark["hit"] or mark.get("quote"):
                fields(mark, "quote")
                require(mark["quote"] in answer, "引文与原答不符")
            # 未重述不抹去主答。只有追答明确推翻先前命中才撤销。
            if mark.get("retract") is True:
                require(i in hits and not mark["hit"], "只能撤销已命中的要点")
                fields(mark, "quote")
                hits.remove(i)
            elif mark["hit"]:
                hits.add(i)
    require(
        grade["category"] != WRONG or len(hits) < size, "判错需指出未命中或矛盾要点"
    )
    require(grade["category"] != RIGHT or len(hits) == size, "正确判定须覆盖全部要点")
    require(grade["category"] != PART or hits, "部分掌握须有命中依据")
    require(grade["score"] != 5 or grade["category"] == RIGHT, "满分与要点结论不符")
    require(grade["score"] != 0 or grade["category"] == WRONG, "零分与要点结论不符")
    return dict(
        score=grade["score"],
        parts=parts,
        category=grade["category"],
        reason=grade["reason"],
        independent=all(x["kind"] == NORMAL for x in parts),
        at=now(),
    )


def feedback(turn, reply):
    """按题次 turn 和锁定模式 reply 返回即时反馈，争议项只返回状态与原因。"""
    if reply == QUIET:
        return {}
    g = turn["grades"][-1]
    if g.get("excluded"):
        return {"已排除": g["reason"]}
    if g.get("pending"):
        return {"待复核": g["reason"]}
    result = dict(score=g["score"], goal=turn["material"]["goal"], analysis=g["reason"])
    # 追答通常只涉及一个要点。保留两次作答的顺序，避免把未复述误判为遗漏。
    details = []
    rubric = turn["material"]["rubric"]
    for slot, part in enumerate(g["parts"]):
        marks = []
        for index, mark in enumerate(part["marks"]):
            # 直接携带对应判据，避免反馈时把引文和相邻评分点错配。
            item = dict(
                criterion=rubric[index]["claim"],
                hit=mark["hit"],
                reason=mark["reason"],
            )
            if mark.get("quote"):
                item["quote"] = mark["quote"]
            if mark.get("retract") is True:
                item["retract"] = True
            marks.append(item)
        details.append(dict(slot=slot, marks=marks))
    result["details"] = details
    if reply == FULL:
        # 保持字符串接口，逐行提供核对依据，由 Agent 结合原题组织面试回答。
        result["reference"] = "\n".join(r["claim"] for r in turn["material"]["rubric"])
    return result
