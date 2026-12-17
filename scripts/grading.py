"""题次级语义判定的结构校验与反馈投影。"""

from storage import fields, require, now

FULL = "评分、分析与参考回答"
QUIET = "直接下一题"
BRIEF = "评分与分析"
REPLIES = {
    FULL: "给分、解释得失并示范短答",
    QUIET: "只展示下一题，保留内部评分",
    BRIEF: "给分和得失，不展示标准回答",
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
            if mark["hit"]:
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
    """按锁定模式裁剪即时回复，争议项隐藏确定结论。"""
    if reply == QUIET:
        return {}
    g = turn["grades"][-1]
    if g.get("excluded"):
        return {"已排除": g["reason"]}
    if g.get("pending"):
        return {"待复核": g["reason"]}
    result = dict(score=g["score"], goal=turn["material"]["goal"], analysis=g["reason"])
    if reply == FULL:
        result["reference"] = (
            "。".join(r["claim"] for r in turn["material"]["rubric"]) + "。"
        )
    return result
