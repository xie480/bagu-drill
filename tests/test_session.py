"""在真实文件库上逐请求重连，模拟 Codex 与本地入口协作。"""

from test_storage import Isolated, s
from test_catalog import load, c
import session as x
import grading as g

CONFIG = dict(
    stack="MySQL",
    version="8.4",
    scene="校招",
    role="后端",
    job="Java 后端",
    rank="应届",
    mode=x.STEP,
    reply=g.FULL,
)


def judgement(text="我的回答", category=g.RIGHT, kind=g.NORMAL):
    """按隔离样本构造语义评价，供状态机测试。"""
    score = {g.RIGHT: 5, g.PART: 3, g.WRONG: 0}[category]
    marks = []
    for i in range(2):
        hit = category == g.RIGHT or (category == g.PART and i == 0)
        marks.append(
            dict(hit=hit, quote=text if hit else "", reason=f"测试要点{i} {hit}")
        )
    return dict(
        score=score,
        reason="测试理由",
        category=category,
        parts=[dict(score=score, reason="测试分析", marks=marks, kind=kind)],
    )


class Flow(Isolated):
    """为场次测试提供反复断开连接的操作接口。"""

    def call(self, fn, **payload):
        """对写请求生成独立标识并通过事务执行，返回业务结果。"""
        with s.connect() as db:
            store = s.Store(db)
            return store.apply(
                dict(payload, action=fn.__name__, request=s.uid(), rev=s.revision(db)),
                fn,
            )["data"]

    def read(self, fn, **payload):
        """只读操作在新连接执行。"""
        with s.connect() as db:
            return fn(s.Store(db), payload)

    def setUp(self):
        """初始化并确认分发资料。"""
        super().setUp()
        r = self.call(c.ingest, batch=load())
        self.call(
            c.confirm, stack="MySQL", version="8.4", token=r["token"], complete=True
        )

    def begin(self, **changes):
        """根据覆盖项开场，返回场次标识。"""
        return self.call(x.start, select=dict(CONFIG, **changes), confirmed=True)["sid"]

    def ask(self, sid, text="如何分析实际现象？", **options):
        """依据实际候选冻结一道隔离测试题。"""
        pick = self.read(x.candidate, sid=sid, **options)
        r = self.call(
            x.ask,
            sid=sid,
            pid=pick["candidate"],
            snapshot=pick["snapshot"],
            question=text,
            difference="更换场景",
            **options,
        )
        self.assertEqual(set(r), {"tid", "condition", "question", "source"})
        self.assertEqual(r["source"], {"type": x.SIMULATED})
        return dict(sid=sid, tid=r["tid"])


class SessionTests(Flow):
    """检验展示、锁定、追问、判分和收尾。"""

    def test_targeted_session(self):
        """首练按专项锁定考点，独立速过不受影响。"""
        cfg = dict(CONFIG, mode=x.FAST)
        self.assertTrue(self.read(x.panel)["targeted_sessions"])
        regular = self.call(x.start, select=cfg, confirmed=True)["sid"]
        self.assertNotEqual(self.read(x.candidate, sid=regular)["candidate"], "plan")
        self.call(x.end, sid=regular)
        for target in (None, "", "missing", [], True):
            with self.assertRaises(s.Invalid):
                self.call(x.start, select=cfg, confirmed=True, target_pid=target)
        with self.assertRaises(s.Invalid):
            self.call(x.start, select=dict(cfg, mode=x.RETRY), confirmed=True, target_pid="plan")
        reply = self.call(x.start, select=cfg, confirmed=True, target_pid="plan")
        self.assertEqual(reply["target_pid"], "plan")
        sid = reply["sid"]
        self.assertEqual(self.read(x.panel)["active"]["target_pid"], "plan")
        self.assertEqual(self.read(x.resume, sid=sid)["target_pid"], "plan")
        chosen = self.read(x.candidate, sid=sid)
        self.assertEqual(chosen["candidate"], "plan")
        self.assertEqual(chosen["gaps"], ["plan"])
        with self.assertRaises(s.Invalid):
            self.read(x.candidate, sid=sid, target_pid="replicate")
        with self.assertRaises(s.Invalid):
            self.read(x.candidate, sid=sid, retest="replicate")
        with self.assertRaises(s.Invalid):
            self.call(x.ask, sid=sid, pid="replicate", snapshot=chosen["snapshot"], question="为何")
        ref = self.ask(sid, text="如何解释 SQL 执行计划？")
        self.call(x.answer, **ref, slot=0, text="我的回答")
        self.call(x.grade, **ref, grade=judgement())
        self.assertIsNone(self.read(x.candidate, sid=sid)["candidate"])
        self.call(x.end, sid=sid)
        recap = self.read(x.recap, sid=sid)
        self.assertEqual(recap["session"]["target_pid"], "plan")
        self.assertEqual(recap["turns"][0]["pid"], "plan")
        again = self.call(x.start, select=cfg, confirmed=True)["sid"]
        self.assertNotEqual(self.read(x.candidate, sid=again)["candidate"], "plan")
        self.assertNotIn("target_pid", self.read(x.resume, sid=again))

    def test_panel(self):
        """面板完整，历史按编号预填，显式选择优先。"""
        panel = self.read(x.panel, select={"stack": "MySQL"})
        self.assertEqual(
            [len(panel[k]) for k in ("scenes", "modes", "replies")], [2, 4, 3]
        )
        self.assertEqual(panel["profiles"][0]["rating"], "暂无画像证据")
        self.assertNotIn("stack", panel["missing"])
        for config in (
            dict(rank=""),
            dict(mode=x.RETRY),
            dict(scene="社招", role="前端"),
            dict(version="5.7"),
        ):
            with self.assertRaises(s.Invalid):
                self.begin(**config)
        sid = self.begin()
        with self.assertRaises(s.Invalid):
            self.begin()
        with self.assertRaises(s.Invalid):
            self.read(x.candidate, sid=sid, mode=x.HARD)
        self.call(x.end, sid=sid)
        data = self.read(x.panel, number=1, select={"rank": "初级"})
        self.assertEqual(data["selected"]["rank"], "初级")
        self.assertEqual(data["missing"], ["mode", "reply"])

    def test_modes(self):
        """不同模式与场景有可验证的资格和优先级差异。"""
        picks = []
        for mode, scene in [
            (x.FAST, "校招"),
            (x.FAST, "社招"),
            (x.STEP, "校招"),
            (x.HARD, "社招"),
        ]:
            sid = self.begin(mode=mode, scene=scene)
            picks.append(self.read(x.candidate, sid=sid))
            self.call(x.end, sid=sid)
        self.assertNotEqual(picks[0]["support"], picks[1]["support"])
        self.assertEqual(picks[2]["level"], "基础")
        self.assertEqual(picks[3]["level"], "挑战")

    def test_source_lifecycle(self):
        """题目出处按场次冻结，改资料后复盘不漂移，追问也不携带主问出处。"""
        sid = self.begin()
        pick = self.read(x.candidate, sid=sid, retest="replicate")
        text = pick["interview_questions"][0]
        args = dict(
            sid=sid, retest="replicate", pid="replicate", snapshot=pick["snapshot"]
        )
        with self.assertRaises(s.Invalid):
            self.call(x.ask, **args, question="新场景？", source={"type": x.INTERVIEW})
        asked = self.call(x.ask, **args, question=text)
        ref = dict(sid=sid, tid=asked["tid"])
        source = asked["source"]
        self.assertEqual(source["type"], x.INTERVIEW)
        self.assertEqual(len(source["links"]), 2)
        self.assertEqual(source["links"][0]["url"], load()["sources"]["i1"]["origin"])
        batch = load()
        point = next(p for p in batch["points"] if p["id"] == "replicate")
        point["jobs"][0]["interview"]["checked"] = False
        self.call(c.ingest, batch=dict(batch, points=[point]))
        self.assertEqual(self.read(x.resume, sid=sid)["source"], source)
        self.call(x.answer, **ref, slot=0, text="日志")
        follow = self.call(x.follow, **ref, text="能具体解释这个过程吗？", index=0)
        self.assertNotIn("source", follow)
        self.assertNotIn("source", self.read(x.resume, sid=sid))
        self.assertEqual(self.read(x.evidence, **ref)["source"], source)
        self.call(x.end, sid=sid)
        self.assertEqual(self.read(x.recap, sid=sid)["turns"][0]["source"], source)

    def test_variant_source(self):
        """考点相关不等于原题相同，变式和旧版题目不会自动挂上面经链接。"""
        sid = self.begin()
        pick = self.read(x.candidate, sid=sid, retest="set")
        text = pick["interview_questions"][0]
        variant = text.replace("UNION ALL", "UNION DISTINCT")
        self.assertNotEqual(text, variant)
        self.ask(sid, variant, retest="set")
        self.assertEqual(self.read(x.resume, sid=sid)["source"], dict(type=x.SIMULATED))
        self.assertEqual(x.main_source(dict(question=text)), dict(type=x.SIMULATED))

    def test_source_preferences(self):
        """三种常规模式优先可用原题，错题复验不推荐照搬旧题。"""
        for mode in (x.FAST, x.STEP, x.HARD):
            sid = self.begin(mode=mode)
            pick = self.read(x.candidate, sid=sid)
            self.assertTrue(pick["interview_questions"])
            self.call(x.end, sid=sid)
        sid = self.begin()
        pick = self.read(x.candidate, sid=sid)
        pid = pick["candidate"]
        asked = self.call(
            x.ask,
            sid=sid,
            pid=pid,
            snapshot=pick["snapshot"],
            question=pick["interview_questions"][0],
        )
        ref = dict(sid=sid, tid=asked["tid"])
        self.call(x.answer, **ref, slot=0, text="没想起来")
        self.call(x.grade, **ref, grade=judgement("没想起来", g.WRONG))
        self.call(x.end, sid=sid)
        for mode in (x.STEP, x.RETRY):
            sid = self.begin(mode=mode)
            self.assertFalse(
                self.read(x.candidate, sid=sid, retest=pid)["interview_questions"]
            )
            self.call(x.end, sid=sid)

    def test_feedback(self):
        """反馈模式不改变内部判分，判分后重复提交会失败。"""
        for reply in g.REPLIES:
            sid = self.begin(reply=reply)
            ref = self.ask(sid)
            with self.assertRaises(s.Invalid):
                self.read(x.evidence, **ref)
            self.call(x.answer, **ref, slot=0, text="我的回答")
            self.assertEqual(self.read(x.resume, sid=sid)["stage"], "待判")
            with self.assertRaises(s.Invalid):
                self.call(x.grade, **ref, grade=judgement("不存在"))
            feedback = self.call(x.grade, **ref, grade=judgement())
            self.assertEqual("reference" in feedback, reply == g.FULL)
            self.assertEqual("score" in feedback, reply != g.QUIET)
            material = self.read(x.evidence, **ref)["material"]
            expected_marks = [
                dict(criterion=item["claim"], **mark)
                for item, mark in zip(
                    material["rubric"], judgement()["parts"][0]["marks"]
                )
            ]
            if reply == g.QUIET:
                self.assertEqual(feedback, {})
            else:
                self.assertEqual(feedback["analysis"], judgement()["reason"])
                self.assertEqual(
                    feedback["details"],
                    [{"slot": 0, "marks": expected_marks}],
                )
                if reply == g.FULL:
                    self.assertEqual(
                        feedback["reference"].splitlines(),
                        [item["claim"] for item in material["rubric"]],
                    )
            self.assertEqual(self.read(x.resume, sid=sid)["feedback"], feedback)
            with self.assertRaises(s.Invalid):
                self.call(x.grade, **ref, grade=judgement())
            with self.assertRaises(s.Invalid):
                self.ask(sid, "如何分析实际现象?")
            self.call(x.end, sid=sid)
            self.assertEqual(len(self.read(x.recap, sid=sid)["turns"][0]["grades"]), 1)

    def test_feedback_after_clarification(self):
        """主答中的误解与追答中的修正分别保留，恢复时不丢失或混合证据。"""
        sid = self.begin()
        ref = self.ask(sid)
        self.call(x.answer, **ref, slot=0, text="范围是整页，直到提交")
        self.call(x.follow, **ref, index=0, text="具体保护多大范围？")
        self.call(x.answer, **ref, slot=1, text="我指的是索引记录")
        grade = judgement()
        original = judgement("直到提交", g.PART)["parts"][0]
        original["marks"] = [
            dict(hit=False, quote="整页", reason="粒度过大"),
            dict(hit=True, quote="直到提交", reason="说清了释放时间"),
        ]
        correction = judgement("索引记录", g.PART)["parts"][0]
        correction["marks"][0].update(reason="已澄清粒度", internal="不应展示")
        correction["marks"][1] = dict(hit=False, reason="未重复主答中的时间")
        grade.update(parts=[original, correction], reason="追答修正后两个要点都已覆盖")
        result = self.call(x.grade, **ref, grade=grade)
        criteria = [
            item["claim"] for item in self.read(x.evidence, **ref)["material"]["rubric"]
        ]
        self.assertEqual(result["score"], 5)
        self.assertEqual(result["analysis"], grade["reason"])
        self.assertEqual(
            result["details"],
            [
                dict(
                    slot=0,
                    marks=[
                        dict(criterion=criteria[index], **mark)
                        for index, mark in enumerate(original["marks"])
                    ],
                ),
                dict(
                    slot=1,
                    marks=[
                        dict(
                            criterion=criteria[0],
                            hit=True,
                            quote="索引记录",
                            reason="已澄清粒度",
                        ),
                        dict(
                            criterion=criteria[1],
                            hit=False,
                            reason="未重复主答中的时间",
                        ),
                    ],
                ),
            ],
        )
        self.assertEqual(self.read(x.resume, sid=sid)["feedback"], result)

    def test_unresolved_feedback(self):
        """争议或排除后仅保留状态与原因，不能透露旧评分、分析或答案。"""
        for flag, label in (("pending", "待复核"), ("excluded", "已排除")):
            turn = dict(grades=[judgement(), {flag: True, "reason": "版本冲突"}])
            for reply in g.REPLIES:
                expected = {} if reply == g.QUIET else {label: "版本冲突"}
                self.assertEqual(g.feedback(turn, reply), expected)

    def test_follow(self):
        """含结束字样的技术回答原样保留，追问额度跨连接有效。"""
        sid = self.begin()
        ref = self.ask(sid)
        self.assertEqual(self.read(x.resume, sid=sid)["stage"], "待答")
        self.call(x.answer, **ref, slot=0, text="事务结束后停止等待")
        self.call(x.follow, **ref, text="何时释放？", index=1)
        self.assertEqual(self.read(x.resume, sid=sid)["slot"], 1)
        with self.assertRaises(s.Invalid):
            self.call(x.follow, **ref, text="再解释？", index=0)
        self.call(x.answer, **ref, slot=1, text="提交")
        grade = judgement("事务结束后停止等待")
        grade["parts"] += judgement("提交")["parts"]
        self.call(x.grade, **ref, grade=grade)
        self.ask(sid, "还有哪些条件？")
        self.call(x.end, sid=sid)
        result = self.read(x.recap, sid=sid)
        self.assertEqual(result["turns"][0]["answers"], ["事务结束后停止等待", "提交"])
        self.assertEqual(result["unanswered"], [[2, "主问"]])
        with self.assertRaises(s.Invalid):
            self.read(x.candidate, sid=sid)

    def test_stop(self):
        """已停止时仅可补判主答，不能继续追问。"""
        sid = self.begin()
        ref = self.ask(sid)
        self.call(x.answer, **ref, slot=0, text="我的回答")
        self.call(x.follow, **ref, text="关键条件？", index=0)
        self.assertEqual(self.call(x.end, sid=sid)["stage"], "待判")
        self.call(x.grade, **ref, grade=judgement(category=g.PART))
        self.assertEqual(self.read(x.recap, sid=sid)["unanswered"], [[1, "追问"]])
        with self.assertRaises(s.Invalid):
            self.call(x.answer, **ref, slot=1, text="迟到")
