"""记录引用、参数与来源在边界条件下仍须可审计。"""

import test_progress as tp
from test_session import Flow, load, s, c, g, x
from drill import execute


class IntegrityTests(Flow):
    """检查备份完整性、依据冲突和更新范围。"""

    def test_broken_reference(self):
        """结构完好的库如果题次引用断裂也不能作为有效备份。"""
        sid = self.begin()
        self.ask(sid)
        with s.connect() as db:
            db.execute("DELETE FROM records WHERE kind='turn'")
        with self.assertRaises(s.Invalid):
            execute(dict(action="backup"))

    def test_cross_purpose(self):
        """相同 URL 不应同时充当岗位面经和技术依据。"""
        batch = load("redis")
        batch["sources"]["redis"]["url"] = batch["sources"]["i2"]["url"]
        with self.assertRaises(s.Invalid):
            c.prepare(batch, batch["points"][0])

    def test_pending_after_change(self):
        """主答后版本口径变动时原判只能进入待复核。"""
        sid = self.begin()
        ref = self.ask(sid)
        self.call(x.answer, **ref, slot=0, text="已答")
        pid = self.read(x.evidence, **ref)["pid"]
        b = load()
        p = next(p for p in b["points"] if p["id"] == pid)
        b["points"] = [dict(p, reason="验证冲突", conflict="版本")]
        self.call(c.ingest, batch=b)
        self.call(x.grade, **ref, grade=dict(pending=True, reason="判定冲突"))
        self.assertEqual(
            execute({"action": "pending"})["data"][0]["reason"], "题目依据已经变化"
        )


class ParameterTests(Flow):
    """使用现有隔离样本程序，限定规则生效范围。"""

    practice = tp.ProgressTests.practice
    publish = tp.ProgressTests.publish

    def test_discount_basis(self):
        """只有独立题、没有重复作答样本时不能发布折减值。"""
        refs = [self.practice(category) for category in (g.WRONG, g.PART, g.RIGHT)]
        with self.assertRaises(s.Invalid):
            self.publish(refs)

    def test_epoch(self):
        """技术依据变化应停用旧规则，并能查到撤回原因。"""
        refs = [
            self.practice(g.WRONG),
            self.practice(g.PART, independent=False),
            self.practice(g.RIGHT),
        ]
        rule = self.publish(refs)
        b = load()
        p = next(p for p in b["points"] if p["id"] == self.pid)
        b["points"] = [dict(p, condition="新条件", reason="口径更新")]
        self.call(c.ingest, batch=b)
        audit = execute(dict(action="audit", stack="MySQL", version="8.4"))["data"]
        self.assertNotIn(self.pid, audit["active"])
        detail = execute(dict(action="audit", rule=rule["id"]))["data"]
        self.assertEqual(detail["rule"]["values"], tp.TEST_VALUES)
        self.assertEqual(detail["withdrawal"]["reason"], "口径更新")
