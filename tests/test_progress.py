"""校准数值只在临时目录测试，不随 Skill 安装。"""

from test_session import Flow, judgement, x, g, s, c
import calibration as cal
import progress as p

KEY = c.scope("MySQL", "8.4")
TEST_VALUES = dict(
    weight=2,
    discount=0.5,
    master=4,
    weak=2,
    map={
        "5": dict(category=g.RIGHT, pos=1, neg=0),
        "0": dict(category=g.WRONG, pos=0, neg=1),
        "3": dict(category=g.PART, pos=0.5, neg=0.25),
    },
)


class ProgressTests(Flow):
    """验证冷启动、审计链、隔离和重算。"""

    def row(self):
        """回读测试点的最新画像。"""
        with s.connect() as db:
            return p.project(s.Store(db), KEY)[self.pid]

    def practice(self, category, kind=g.NORMAL, independent=True, mode=x.STEP):
        """完成一场单题样本，按需主动复测。"""
        sid = self.begin(mode=mode)
        if not hasattr(self, "pid"):
            self.pid = self.read(x.candidate, sid=sid)["candidate"]
        ref = self.ask(
            sid, f"如何处理情境{sid}？", retest=self.pid, independent=independent
        )
        self.call(x.answer, **ref, slot=0, text="我的回答")
        self.call(x.grade, **ref, grade=judgement(category=category, kind=kind))
        self.call(x.end, sid=sid)
        return ref

    def publish(self, refs, previous=None, **updates):
        """提交仅限本测试库的审计样本及参数。"""
        return self.call(
            cal.calibrate,
            stack="MySQL",
            version="8.4",
            pid=self.pid,
            reason="隔离测试",
            comparison="比较变式",
            review="复查",
            basis={k: "隔离对照" for k in TEST_VALUES},
            verified_real=True,
            previous=previous,
            samples=[r["tid"] for r in refs],
            values=dict(TEST_VALUES, **updates),
        )

    def test_cold(self):
        """无校准不评级，猜测和复述不能解决错题。"""
        ref = self.practice(g.WRONG)
        self.assertEqual(self.row()["status"], p.CHECK)
        with self.assertRaises(s.Invalid):
            self.publish([ref])
        self.call(cal.repeat, **ref, text="讲解后原话")
        self.practice(g.RIGHT, g.GUESS)
        self.practice(g.RIGHT, g.ECHO)
        self.assertEqual(self.row()["open"], [ref["tid"]])
        good = self.practice(g.RIGHT, mode=x.RETRY)
        self.assertEqual(self.row()["resolved"], good["tid"])
        self.assertFalse(self.row()["open"])
        self.assertEqual(self.row()["wrong"], 1)

    def test_audit(self):
        """三类贡献分列，折减后规则重算可重现双侧冲突。"""
        refs = [
            self.practice(g.WRONG),
            self.practice(g.PART, independent=False),
            self.practice(g.RIGHT),
        ]
        rule = self.publish(refs)
        row = self.row()
        self.assertEqual(row["status"], p.WEAK)
        self.assertEqual((row["positive"], row["negative"]), (2.5, 2.25))
        self.assertEqual(row["contributions"][1]["factor"], 0.5)
        updated = self.publish(refs, rule["id"], master=2)
        self.assertEqual(updated["old"], TEST_VALUES)
        self.assertEqual(updated["before"], row)
        self.assertTrue(updated["after"]["conflict"])
        self.assertEqual(self.row()["status"], p.CHECK)
        withdrawn = self.call(dispute, **refs[0], reason="争议")
        self.assertEqual(withdrawn["withdrawn"], [updated["id"]])
        self.assertEqual(self.row()["negative"], 0)
        self.assertEqual(self.row()["wrong"], 0)
        self.call(
            cal.review, **refs[0], reason="核实", grade=judgement(category=g.PART)
        )
        self.assertEqual(len(self.row()["history"]), 3)

    def test_new_error_after_mastery(self):
        """正向累计达标后新产生的错题仍可独立复验。"""
        refs = [
            self.practice(g.WRONG),
            self.practice(g.PART, independent=False),
            self.practice(g.RIGHT),
        ]
        self.publish(refs, weak=8)
        self.practice(g.RIGHT)
        self.practice(g.WRONG)
        self.assertTrue(self.row()["open"])
        self.assertEqual(self.row()["status"], p.CHECK)
        self.practice(g.RIGHT, mode=x.RETRY)
        self.assertFalse(self.row()["open"])

    def test_mastery(self):
        """已掌握默认排除，允许主动复验；非样本争议只撤回对应贡献。"""
        refs = [
            self.practice(g.WRONG),
            self.practice(g.PART, independent=False),
            self.practice(g.RIGHT),
        ]
        self.publish(refs, weak=8)
        ref = self.practice(g.RIGHT)
        self.assertEqual(self.row()["status"], p.KNOWN)
        sid = self.begin()
        self.assertNotEqual(self.read(x.candidate, sid=sid)["candidate"], self.pid)
        self.assertEqual(
            self.read(x.candidate, sid=sid, retest=self.pid)["candidate"], self.pid
        )
        self.call(dispute, **ref, reason="版本冲突")
        self.assertEqual(self.row()["positive"], 2.5)
        self.call(cal.review, **ref, reason="无法判定", exclude=True)
        self.assertEqual(self.row()["status"], p.CHECK)


def dispute(store, q):
    """用正式争议操作名触发隔离流程。"""
    return cal.review(store, q)
