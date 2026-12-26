"""用实际分发包检查来源、岗位、版本及补包升级。"""

from test_session import Flow, c, judgement, load, s, x
from drill import catalog, seed

PACKS = {"redis": 32, "mq": 12, "rocketmq": 10, "kafka": 10, "rabbitmq": 9}


class Packs(Flow):
    """新包和旧库均使用独立临时目录。"""

    def test_integrity(self):
        """遍历所有新增考点，校验版本、唯一性、出处、适用范围和难度。"""
        questions = set()
        for name, count in PACKS.items():
            batch = load(name)
            points = batch["points"]
            self.assertEqual(len(points), count)
            self.assertEqual(len({p["id"] for p in points}), count)
            self.assertEqual(len({p["goal"] for p in points}), count)
            self.assertEqual({p["level"] for p in points}, set(c.LEVELS))
            used = set()
            for raw in points:
                point = c.prepare(batch, raw)
                used.update(point["refs"])
                self.assertTrue(point["technical"])
                self.assertTrue(point["terms"])
                normalized = c.normalize(point["simulation"]["question"])
                self.assertNotIn(normalized, questions)
                questions.add(normalized)
                for scene in c.SCENES:
                    cfg = dict(scene=scene, role="后端")
                    self.assertTrue(c.ready(point, cfg))
                    self.assertFalse(c.ready(point, dict(cfg, role="前端")))
                    for links in c.interviews(point, cfg).values():
                        self.assertTrue(
                            {link["url"] for link in links} <= c.matches(point, cfg)
                        )
            self.assertEqual(used, set(batch["sources"]))
            self.assertEqual(self.call(seed, name=name)["ready"], count)

    def test_simulation(self):
        """模拟题不增加面经数，技术依据未核验时仍不可练。"""
        batch = load("mq")
        raw = batch["points"][0]
        self.assertFalse(c.matches(c.prepare(batch, raw)))
        raw["rubric"][0]["checked"] = False
        self.assertFalse(c.ready(c.prepare(batch, raw)))
        raw["simulation"]["scenes"] = ["未知"]
        with self.assertRaises(s.Invalid):
            c.prepare(batch, raw)

    def test_upgrade(self):
        """旧 AOF 只有岗位依据，补包不能覆盖本地资料、历史或未答追问。"""
        batch = load("redis")
        old = batch["points"][0]
        old.pop("simulation")
        old["terms"].append("本地别名")
        batch["points"] = [old]
        scope = dict(stack="Redis", version="7.0")
        token = self.call(c.ingest, batch=batch)["token"]
        self.call(c.confirm, **scope, token=token, complete=True)
        sid = self.begin(**scope, scene="社招")
        ref = self.ask(sid)
        self.call(x.answer, **ref, slot=0, text="重放写日志")
        self.call(x.follow, **ref, index=1, text="文件组织有什么特点？")
        before = self.read(x.resume, sid=sid)
        with self.assertRaises(s.Invalid):
            self.call(seed, name="redis")
        result = self.call(seed, name="redis", missing_only=True)
        self.assertEqual(len(result["changed"]), PACKS["redis"] - 1)
        self.assertNotIn("aof", result["changed"])
        self.assertEqual(before, self.read(x.resume, sid=sid))
        self.assertIn("本地别名", self.read(catalog, **scope, pid="aof")["terms"])
        self.assertFalse(self.read(catalog, **scope)["confirmed"])
        self.call(c.confirm, **scope, token=result["token"], complete=True)
        self.assertFalse(self.call(seed, name="redis", missing_only=True)["changed"])
        self.assertTrue(self.read(catalog, **scope)["confirmed"])
        self.call(x.answer, **ref, slot=1, text="基文件和增量文件")
        grade = judgement("重放写日志")
        grade["parts"] += judgement("基文件和增量文件")["parts"]
        self.call(x.grade, **ref, grade=grade)
        self.call(x.end, sid=sid)
        recap = self.read(x.recap, sid=sid)
        self.assertEqual(recap["current"]["coverage"], [1, PACKS["redis"]])
        self.assertEqual(
            recap["turns"][0]["answers"], ["重放写日志", "基文件和增量文件"]
        )
