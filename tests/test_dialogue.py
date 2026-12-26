"""用自然口语和人工标注验证评分证据，不模拟模型自动理解能力。"""

from test_progress import dispute
from test_session import Flow, c, g, judgement, load, x
from drill import seed
import calibration


class Dialogue(Flow):
    """逐题验证引文、追答和争议的记录与反馈。"""

    def open_point(self, name, pid):
        """按包名和考点开场，返回题次引用。"""
        batch = load(name)
        scope = dict(stack=batch["stack"], version=batch["version"])
        token = self.call(seed, name=name)["token"]
        self.call(c.confirm, **scope, token=token, complete=True)
        sid = self.begin(**scope, reply=g.BRIEF)
        pick = self.read(x.candidate, sid=sid, retest=pid)
        return self.ask(sid, pick["simulation_question"], retest=pid)

    def test_colloquial_review(self):
        """原答没用标准术语，争议复核后保留旧判并只计一次。"""
        ref = self.open_point("rabbitmq", "ack")
        text = "我等这笔账在库里提交了再从原来的通道回个收到。万一没回成又送来，就拿流水号挡一下，别记两次。"
        self.call(x.answer, **ref, slot=0, text=text)
        first = judgement("提交了再从原来的通道回个收到", g.PART)
        first["reason"] = "确认时机正确，漏判了重投处理"
        self.call(x.grade, **ref, grade=first)
        self.call(dispute, **ref, reason="我说过拿流水号挡一下")
        self.assertIn("待复核", self.read(x.resume, sid=ref["sid"])["feedback"])
        corrected = judgement("提交了再从原来的通道回个收到")
        corrected["reason"] = "确认时机和按流水号防重都已说清"
        corrected["parts"][0]["marks"][1].update(
            quote="拿流水号挡一下", reason="防止重复入账"
        )
        self.call(calibration.review, **ref, grade=corrected, reason="原话支持幂等处理")
        result = self.read(x.resume, sid=ref["sid"])["feedback"]
        self.assertEqual(result["score"], 5)
        self.assertNotIn("reference", result)
        self.assertEqual(result["details"][0]["marks"][1]["quote"], "拿流水号挡一下")
        self.call(x.end, sid=ref["sid"])
        recap = self.read(x.recap, sid=ref["sid"])
        self.assertEqual(recap["current"]["coverage"][0], 1)
        self.assertEqual(len(recap["turns"][0]["grades"]), 3)
        self.assertEqual(recap["turns"][0]["answers"], [text])

    def test_corrected_follow(self):
        """追答只纠正解锁动作，评分仍保留主答申请条件。"""
        ref = self.open_point("redis", "lock")
        main = "我用 NX 加过期时间和随机值。结束就直接删。"
        extra = "不能直接删，用脚本核对随机值，是我的才删。旧线程写库还得单独拦。"
        self.call(x.answer, **ref, slot=0, text=main)
        self.call(x.follow, **ref, index=1, text="另一个线程已经拿到同名锁呢？")
        self.call(x.answer, **ref, slot=1, text=extra)
        grade = judgement()
        initial = judgement("NX 加过期时间和随机值", g.PART)["parts"][0]
        initial["marks"][1].update(quote="直接删", reason="可能删掉新锁")
        final = judgement("用脚本核对随机值，是我的才删", g.PART)["parts"][0]
        final["marks"].reverse()
        grade.update(parts=[initial, final], reason="已纠正解锁方式并指出租约边界")
        result = self.call(x.grade, **ref, grade=grade)
        self.assertEqual(result["score"], 5)
        self.assertEqual([part["slot"] for part in result["details"]], [0, 1])
        self.assertEqual(self.read(x.evidence, **ref)["answers"], [main, extra])
