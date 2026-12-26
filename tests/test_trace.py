"""无聊天历史时能循着画像找回原题和依据。"""

from test_session import Flow, x, g, c, judgement, load, s
from drill import execute


class TraceTests(Flow):
    """覆盖跨场回查、快照与输入边界。"""

    def test_history(self):
        """只凭栈和考查点查错题，回到原场次、原题及原始评分。"""
        sid = self.begin()
        ref = self.ask(sid)
        self.call(x.answer, **ref, slot=0, text="我的回答")
        self.call(x.grade, **ref, grade=judgement(category=g.WRONG))
        self.call(x.end, sid=sid)
        scope = dict(stack="MySQL", version="8.4")
        pid = execute(dict(action="profile", **scope))["data"]["top5"][0]
        row = execute(dict(action="profile", pid=pid, **scope))["data"]
        self.assertEqual(row["latest"]["sid"], sid)
        detail = execute(dict(action="evidence", **row["links"][0]))["data"]
        self.assertEqual(detail["answers"], ["我的回答"])
        self.assertEqual(detail["grades"][0]["score"], 0)
        self.assertEqual(execute({"action": "sessions"})["data"][0]["sid"], sid)

    def test_snapshot(self):
        """仅换来源标识时保留历史依据与技术口径。"""
        scope = dict(stack="Redis", version="7.0")
        b = load("redis")
        self.call(c.ingest, batch=b)
        p = execute(dict(action="catalog", pid="aof", **scope))["data"]
        b["sources"]["new"] = b["sources"].pop("redis")
        for point in b["points"]:
            for item in point["rubric"]:
                if item["ref"] == "redis":
                    item["ref"] = "new"
        self.call(c.ingest, batch=b)
        latest = execute(dict(action="catalog", pid="aof", **scope))["data"]
        self.assertEqual(latest["epoch"], p["epoch"])
        self.assertEqual(
            execute(dict(action="material", snapshot=latest["previous"]))["data"], p
        )

    def test_out_of_range(self):
        """越界、布尔得分和空引文不写入评分。"""
        sid = self.begin()
        ref = self.ask(sid)
        self.call(x.answer, **ref, slot=0, text="我的回答")
        for score in (6, -1, False, 2.5):
            with self.assertRaises(s.Invalid):
                self.call(x.grade, **ref, grade=dict(judgement(), score=score))
        with self.assertRaises(s.Invalid):
            self.call(x.grade, **ref, grade=judgement(""))
        self.assertFalse(self.read(x.evidence, **ref)["grades"])
