"""跨场选题、证据修正与范围边界的回归用例。"""

from test_session import Flow, c, g, judgement, load, s, x


class Boundaries(Flow):
    """用独立连接模拟不同窗口接续同一练习。"""

    def wrong(self, text, **options):
        """按题干和选题参数完成一次错答，返回考点身份。"""
        sid = self.begin()
        ref = self.ask(sid, text, **options)
        self.call(x.answer, **ref, slot=0, text="我的回答")
        self.call(x.grade, **ref, grade=judgement(category=g.WRONG))
        self.call(x.end, sid=sid)
        return self.read(x.evidence, **ref)["pid"]

    def test_version_advice(self):
        """未接入版本不能沿用其他版本的错题推荐。"""
        self.wrong("为什么会等待？")
        panel = self.read(x.panel, select=dict(stack="MySQL", version="5.7"))
        self.assertEqual(panel["advice"]["mode"], x.STEP)

    def test_retry_history(self):
        """即使上次题干不同，也不能把更早原题当独立复验。"""
        pid = self.wrong("为什么会等待？")
        self.wrong("改成并发写入会怎样？", retest=pid)
        sid = self.begin(mode=x.RETRY)
        with self.assertRaises(s.Invalid):
            self.ask(sid, "为什么会等待？", independent=True)

    def test_skip_with_text(self):
        """相互矛盾的请求不能静默丢弃末答。"""
        ref = self.ask(self.begin())
        with self.assertRaises(s.Invalid):
            self.call(x.end, **ref, slot=0, text="保留这句", skip=True)
        self.assertEqual(self.read(x.resume, sid=ref["sid"])["stage"], "待答")

    def test_boolean_slot(self):
        """布尔值不是作答位置。"""
        ref = self.ask(self.begin())
        with self.assertRaises(s.Invalid):
            self.call(x.answer, **ref, slot=False, text="错误位置")

    def test_retract(self):
        """追答明确撤销原结论后不应继续算满分。"""
        grade = judgement()
        follow = judgement("我收回第一点", g.WRONG)["parts"][0]
        follow["marks"][0].update(retract=True, quote="我收回第一点")
        grade["parts"].append(follow)
        turn = dict(answers=["我的回答", "我收回第一点"], material=load()["points"][0])
        with self.assertRaises(s.Invalid):
            g.validate(turn, grade)
        grade.update(score=3, category=g.PART)
        self.assertEqual(g.validate(turn, grade)["score"], 3)

    def test_source_fragment(self):
        """同一原帖不同锚点只算一条岗位证据。"""
        batch = load("redis")
        point = batch["points"][0]
        url = batch["sources"]["i2"]["url"] + "#second"
        batch["sources"]["i4"] = dict(batch["sources"]["i2"], url=url, origin=url)
        self.assertEqual(len(c.matches(c.prepare(batch, point))), 1)

    def test_invalidate_same_content(self):
        """显式撤销证据时即使文字相同也必须换代。"""
        batch = load()
        batch["points"] = [dict(batch["points"][0], invalidate=True, reason="证据撤销")]
        self.assertEqual(
            self.call(c.ingest, batch=batch)["changed"], [batch["points"][0]["id"]]
        )
