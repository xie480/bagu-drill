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

    def test_interview_evidence(self):
        """只引用本场原帖中逐题核实的问法，按题目区分同一面经中的不同轮次。"""
        batch = load()
        raw = next(p for p in batch["points"] if p["id"] == "replicate")
        config = dict(role="后端", scene="校招")
        point = c.prepare(batch, raw)
        text = raw["jobs"][0]["interview"]["question"]
        links = c.interviews(point, config)[text]
        self.assertEqual(
            [link["label"] for link in links],
            ["腾讯 · CSIG · 二面", "百度智能云 · 数据库部门 · 二面"],
        )
        social = c.interviews(point, dict(config, scene="社招"))
        self.assertEqual([link["label"] for link in social[text]], ["海量数据 · 二面"])
        self.assertFalse(c.interviews(point, dict(config, role="前端")))
        raw["jobs"][0]["interview"]["checked"] = False
        batch["sources"]["n2"]["origin"] = "https://example.org/first"
        self.assertFalse(c.interviews(c.prepare(batch, raw), config))
        raw["jobs"][0]["interview"]["locator"] = ""
        with self.assertRaises(s.Invalid):
            c.prepare(batch, raw)

    def test_link_limit(self):
        """同一帖子不同锚点只算一次，最多展示三条独立链接，缺失字段不推断。"""
        batch = load()
        raw = next(p for p in batch["points"] if p["id"] == "set")
        job = raw["jobs"][0]
        del job["interview"]["round"]
        for i, path in enumerate(("a#one", "a#two", "b", "c")):
            url = "https://example.org/" + path
            ref = f"copy{i}"
            batch["sources"][ref] = dict(batch["sources"]["n2"], url=url, origin=url)
            raw["jobs"].append(dict(job, ref=ref))
        point = c.prepare(batch, raw)
        links = c.interviews(point, dict(role="后端", scene="校招"))[
            job["interview"]["question"]
        ]
        self.assertEqual(len(links), 3)
        self.assertEqual(links[0]["label"], "百度智能云 · 数据库部门")
        self.assertEqual(links[-1]["url"], "https://example.org/b")

    def test_original_pack(self):
        """升级前相同指纹可只读获取出处，不给本地改过的资料套用随包题目。"""
        batch = load()
        raw = next(p for p in batch["points"] if p["id"] == "set")
        del raw["jobs"][0]["interview"]
        point = c.prepare(batch, raw)
        config = dict(role="后端", scene="校招")
        old = dict(point, hash=s.digest(point))
        self.assertTrue(c.interviews(old, config))
        self.assertNotIn("interview", old["jobs"][0])
        changed = dict(point, condition="不同的技术场景")
        self.assertFalse(c.interviews(dict(changed, hash=s.digest(changed)), config))
        self.assertFalse(c.interviews(dict(old, previous="已撤下题目"), config))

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
        p.pop("simulation")  # 复现旧版仅依赖面经的准入规则。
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
        b["points"] = [p] + [dict(p, id=k, goal=k) for k in "abc"]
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
