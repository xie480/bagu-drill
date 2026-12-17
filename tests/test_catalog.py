"""从实际分发格式验证通用接入与来源约束。"""

import json
from test_storage import Isolated, ROOT, s
import catalog as c


def load(name="mysql"):
    """读取指定的公开资料包供隔离测试使用。"""
    return json.loads(
        (ROOT / "resources" / (name + ".json")).read_text(encoding="utf8")
    )


class CatalogTests(Isolated):
    """覆盖资料身份、缺口和确认生命周期。"""

    def test_two_stacks(self):
        """同一入口接入两栈，重复入库不改变已确认范围。"""
        with s.connect() as db:
            store = s.Store(db)
            for name in ("mysql", "redis"):
                b = load(name)
                q = dict(stack=b["stack"], version=b["version"])
                result = c.ingest(store, dict(batch=b))
                self.assertEqual(result["ready"], len(b["points"]))
                self.assertEqual(len(result["changed"]), result["ready"])
                with self.assertRaises(s.Invalid):
                    c.confirm(store, dict(q, complete=True, token="old"))
                c.confirm(store, dict(q, complete=True, token=result["token"]))
                self.assertFalse(c.ingest(store, dict(batch=b))["changed"])
                self.assertEqual(store.get("confirmed", c.scope(**q)), result["token"])
            self.assertEqual(len(store.all("catalog")), 2)

    def test_eligibility(self):
        """只有转载、判据未核验、冲突和错误版本不能放行。"""
        b = load("redis")
        p = b["points"][0]
        for source in b["sources"].values():
            if source["type"] == "面经":
                source["origin"] = "https://example.org/original"
        self.assertFalse(c.ready(c.prepare(b, p)))
        b = load("redis")
        p = b["points"][0]
        p["rubric"][0]["checked"] = False
        self.assertFalse(c.ready(c.prepare(b, p)))
        p["rubric"][0]["checked"] = True
        self.assertFalse(c.ready(c.prepare(b, dict(p, conflict="版本冲突"))))
        with self.assertRaises(s.Invalid):
            c.prepare(dict(b, version="6"), p)
        with self.assertRaises(s.Invalid):
            c.prepare(b, dict(p, rubric=p["jobs"]))
        with self.assertRaises(s.Invalid):
            c.public("https://user:pw@example.org")

    def test_identity(self):
        """合并后旧标识退役，拆分不删除原始快照。"""
        b = load("redis")
        p = b["points"][0]
        b["points"] += [dict(p, id=k, goal=k) for k in "abc"]
        with s.connect() as db:
            store = s.Store(db)
            c.ingest(store, dict(batch=b))
            q = dict(stack="Redis", version="7.0", reason="隔离测试")
            self.assertEqual(
                c.reorganize(store, dict(q, source="a", targets=["b"]))["total"], 3
            )
            self.assertEqual(
                c.reorganize(store, dict(q, source="b", targets=["aof", "c"]))["total"],
                2,
            )
            self.assertEqual(len(store.all("material")), 4)
            with self.assertRaises(s.Invalid):
                c.ingest(store, dict(batch=b))
