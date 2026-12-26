"""联验结束、离线恢复、局部判据变更和跨版本历史。"""

from test_session import Flow, judgement, x, g, s, c, load
import maintenance as m
from drill import execute


class MaintenanceTests(Flow):
    """在已练习的公开资料上验证更新边界。"""

    def test_offline(self):
        """离线不能伪报完成，更新只撤销受影响点。"""
        sid = self.begin()
        refs = []
        for text in ("第一道？", "第二道？"):
            ref = self.ask(sid, text)
            self.call(x.answer, **ref, slot=0, text="我的回答")
            self.call(x.grade, **ref, grade=judgement(category=g.WRONG))
            refs.append(ref)
        self.call(x.end, sid=sid)
        self.call(m.maintain, sid=sid, blocked="离线")
        self.assertIn(sid, self.read(x.panel)["pending"])
        plan = self.read(m.plan, sid=sid)
        first, second = [self.read(x.evidence, **ref) for ref in refs]
        pid = first["pid"]
        batch = load()
        p = next(p for p in batch["points"] if p["id"] == pid)
        p.update(conflict="测试冲突", reason="隔离版本测试")
        batch["points"] = [p]
        payload = dict(
            sid=sid,
            observed="测试",
            release="https://example.org/release",
            difference="仅测试",
            calibration="缺少样本",
            batch=batch,
            checks={},
        )
        with self.assertRaises(s.Invalid):
            self.call(m.maintain, **payload)
        payload["checks"] = {
            url: dict(
                finding="隔离测试",
                affected=[pid]
                if pid in row["points"] and row["type"] == "官方"
                else [],
            )
            for url, row in plan["links"].items()
        }
        result = self.call(m.maintain, **payload)
        self.assertTrue(result["changed"][pid]["retest"])
        self.assertNotIn(sid, self.read(x.panel)["pending"])
        scope = dict(stack="MySQL", version="8.4")
        self.assertFalse(
            execute(dict(action="catalog", pid=pid, **scope))["data"]["technical"]
        )
        self.assertEqual(
            execute(dict(action="profile", pid=pid, **scope))["data"]["status"],
            "待验证",
        )
        self.assertEqual(
            execute(dict(action="profile", pid=second["pid"], **scope))["data"][
                "wrong"
            ],
            1,
        )
        self.assertEqual(self.read(x.evidence, **refs[0]), first)

    def test_exhaustion(self):
        """动态栈确认前、场内无题时均不自动切换或收尾。"""
        batch = load("redis")
        batch["points"] = batch["points"][:1]
        data = self.call(c.ingest, batch=batch)
        scope = dict(stack="Redis", version="7.0")
        with self.assertRaises(s.Invalid):
            self.begin(**scope, scene="社招")
        self.call(c.confirm, **scope, token=data["token"], complete=True)
        sid = self.begin(**scope, scene="社招")
        ref = self.ask(sid)
        self.call(x.answer, **ref, slot=0, text="我的回答")
        self.call(x.grade, **ref, grade=judgement())
        pick = self.read(x.candidate, sid=sid)
        self.assertIsNone(pick["candidate"])
        self.assertTrue(pick["suggest"])
        self.assertEqual(self.read(x.panel)["active"]["sid"], sid)
        self.assertEqual(
            self.read(x.candidate, sid=sid, variants=True)["candidate"], "aof"
        )
