"""前向试练与代码审查发现的边界回归。"""

from test_session import Flow, x, g, s, judgement, load, c
from drill import execute


class ReviewTests(Flow):
    """防止补判、候选变更和非法输入破坏业务事实。"""

    def test_post_grade(self):
        """提前结束后的补判应同步场末画像，猜错保留错题但无掌握贡献。"""
        sid = self.begin()
        ref = self.ask(sid)
        self.call(x.answer, **ref, slot=0, text="猜是索引")
        self.call(x.end, sid=sid)
        self.call(x.grade, **ref, grade=judgement("猜是索引", g.WRONG, g.GUESS))
        report = self.read(x.recap, sid=sid)
        self.assertEqual(report["session"]["after"], report["current"])
        self.assertEqual(report["current"]["top5"], [report["turns"][0]["pid"]])

    def test_false_variant(self):
        """同场不能把旧题仅换标点再次提问，复测变式须显式开启。"""
        sid = self.begin()
        ref = self.ask(sid)
        self.call(x.answer, **ref, slot=0, skip=True)
        pid = self.read(x.candidate, sid=sid, variants=True)["candidate"]
        with self.assertRaises(s.Invalid):
            self.ask(sid, "如何分析实际现象!", variants=True, retest=pid)

    def test_pending_claim(self):
        """命中不足或分值与结论冲突不能进入画像。"""
        sid = self.begin()
        ref = self.ask(sid)
        self.call(x.answer, **ref, slot=0, text="我的回答")
        grade = judgement()
        grade["category"] = g.WRONG
        grade["score"] = 1
        with self.assertRaises(s.Invalid):
            self.call(x.grade, **ref, grade=grade)
        self.call(x.grade, **ref, grade=dict(pending=True, reason="依据不全"))
        self.assertEqual(execute({"action": "pending"})["data"][0]["tid"], ref["tid"])

    def test_public_coverage(self):
        """公开包按领域清单和岗位逐项核验，禁止同一转载重复计数。"""
        batch = load()
        self.assertEqual(
            {p["area"].replace(" ", "") for p in batch["points"]},
            set(
                "架构与存储引擎 表设计与类型 SQL与关联查询 索引结构与访问 优化器与执行计划 观测与慢查询 事务与隔离 MVCC与可见性 锁与并发控制 日志与崩溃恢复 复制与读写分离 备份与时间点恢复 数据分布与扩展 访问安全".split()
            ),
        )
        for p in batch["points"]:
            self.assertTrue(c.ready(c.prepare(batch, p)), p["id"])
        for scene, count in (("校招", 21), ("社招", 18)):
            result = execute(
                dict(
                    action="catalog",
                    stack="MySQL",
                    version="8.4",
                    filter=dict(role="后端", scene=scene),
                )
            )["data"]
            self.assertEqual(result["ready"], count)

    def test_recency(self):
        """浅至深应按最近有效表现调整并避免先前原题。"""
        sid = self.begin()
        ref = self.ask(sid)
        self.call(x.answer, **ref, slot=0, text="我的回答")
        self.call(x.grade, **ref, grade=judgement())
        self.assertEqual(self.read(x.candidate, sid=sid)["level"], "机制")

    def test_recovery_guard(self):
        """已结束但尚未判分不能被新场次掩盖。"""
        sid = self.begin()
        ref = self.ask(sid)
        self.call(x.end, **ref, slot=0, text="先回答再结束")
        with self.assertRaises(s.Invalid):
            self.begin()
        self.assertEqual(self.read(x.resume, sid=sid)["stage"], "待判")
