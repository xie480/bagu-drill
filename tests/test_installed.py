"""离仓安装后只经实际 CLI 和 JSON 协议练习，禁用真实用户库。"""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_storage import ROOT
from test_session import CONFIG, g, x, judgement, load


class Installed(unittest.TestCase):
    """隔离用户目录，交替使用两个工作目录和全新解释器。"""

    def setUp(self):
        """安装最小运行包并创建两个互不依赖的工作区。"""
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.env = dict(
            os.environ,
            LOCALAPPDATA=str(root / "profile"),
            CODEX_HOME=str(root / "codex"),
        )
        # 自定义库优先级高于 LOCALAPPDATA，不能让测试继承用户库。
        self.env.pop("BAGU_DRILL_DATA_DIR", None)
        self.folders = [root / "第一工作区", root / "second"]
        for folder in self.folders:
            folder.mkdir()
        result = self.launch(ROOT / "install.py")
        self.script = Path(result.stdout.strip()) / "scripts" / "drill.py"
        self.assertTrue(self.script.is_file())
        self.assertNotEqual(self.launch(ROOT / "install.py", check=False).returncode, 0)
        self.rev = 0

    def launch(self, script, data="", check=True):
        """从另一个目录启动独立进程并捕获输出。"""
        self.folders.reverse()
        return subprocess.run(
            [sys.executable, "-B", "-X", "utf8", str(script)],
            env=self.env,
            cwd=self.folders[0],
            text=True,
            encoding="utf8",
            input=data,
            capture_output=True,
            check=check,
            timeout=15,
        )

    def cli(self, action, fail=False, **values):
        """按真实调用契约传递请求标识与修订号，失败不推进。"""
        payload = dict(
            values,
            action=action,
            rev=self.rev,
            request=getattr(self, "request", "init"),
        )
        result = self.launch(
            self.script, json.dumps(payload, ensure_ascii=False), check=not fail
        )
        body = json.loads(result.stdout)
        if fail:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("error", body)
            return body
        self.rev = body["rev"]
        self.request = body["next"]
        return body["data"]

    def test_installed(self):
        """验证安装、三种可见反馈、四模式、复验、恢复和资料不足。"""
        self.cli("panel", fail=True)
        self.cli("init")
        self.assertFalse(self.cli("panel")["profiles"])
        for name in ("mysql", "redis"):
            scope = dict(stack=load(name)["stack"], version=load(name)["version"])
            result = (
                self.cli("seed", name=name)
                if name == "mysql"
                else self.cli("ingest", batch=load(name))
            )
            self.cli(
                "start",
                fail=True,
                select=dict(CONFIG, **scope, scene="社招"),
                confirmed=True,
            )
            self.cli("confirm", **scope, token=result["token"], complete=True)
        self.cli(
            "start", fail=True, select=dict(CONFIG, version="未知"), confirmed=True
        )
        for mode, reply in (
            (x.FAST, g.QUIET),
            (x.RETRY, g.FULL),
            (x.HARD, g.BRIEF),
            (x.STEP, g.FULL),
        ):
            config = dict(CONFIG, mode=mode, reply=reply)
            if mode == x.STEP:
                config.update(scope, scene="社招", rank="中级")
            sid = self.cli("start", select=config, confirmed=True)["sid"]
            pick = self.cli("candidate", sid=sid)
            question = (
                pick["interview_questions"][0]
                if mode == x.FAST
                else f"给定{mode}测试场景，如何判断？"
            )
            asked = self.cli(
                "ask",
                sid=sid,
                pid=pick["candidate"],
                snapshot=pick["snapshot"],
                question=question,
                difference="隔离变式",
                independent=True,
            )
            tid = asked["tid"]
            source = asked["source"]
            self.assertEqual(
                source["type"], x.INTERVIEW if mode == x.FAST else x.SIMULATED
            )
            self.assertEqual(self.cli("resume", sid=sid)["source"], source)
            ref = dict(sid=sid, tid=tid)
            self.assertEqual(self.cli("resume", sid=sid)["question"], question)
            self.cli("answer", **ref, slot=0, text="我的回答")
            self.assertEqual(self.cli("resume", sid=sid)["stage"], "待判")
            self.assertEqual(self.cli("evidence", **ref)["answers"], ["我的回答"])
            grade = judgement(category=g.WRONG if mode == x.FAST else g.RIGHT)
            if mode == x.HARD:
                self.cli("follow", **ref, index=1, text="条件是什么？")
                self.assertEqual(self.cli("resume", sid=sid)["slot"], 1)
                self.cli("answer", **ref, slot=1, text="补充")
                grade["parts"] += judgement("补充")["parts"]
            result = self.cli("grade", **ref, grade=grade)
            self.assertEqual("reference" in result, reply == g.FULL)
            self.assertEqual("score" in result, reply != g.QUIET)
            if reply == g.QUIET:
                self.assertEqual(result, {})
            else:
                material = self.cli("evidence", **ref)["material"]
                self.assertEqual(
                    result["details"],
                    [
                        dict(
                            slot=i,
                            marks=[
                                dict(criterion=item["claim"], **mark)
                                for item, mark in zip(material["rubric"], part["marks"])
                            ],
                        )
                        for i, part in enumerate(grade["parts"])
                    ],
                )
                self.assertEqual(self.cli("resume", sid=sid)["feedback"], result)
            if mode == x.STEP:
                self.assertIsNone(self.cli("candidate", sid=sid)["candidate"])
            self.cli("end", sid=sid)
            recap = self.cli("recap", sid=sid)
            self.assertEqual(recap["turns"][0]["source"], source)
            self.assertEqual(recap["turns"][0]["answers"][0], "我的回答")
            if mode == x.RETRY:
                self.assertFalse(recap["current"]["top5"])
            self.cli("maintain", sid=sid, blocked="隔离断网场景")
            self.assertIn(sid, self.cli("panel")["pending"])
        backup = self.cli("backup")
        self.assertEqual(
            json.loads(
                self.launch(
                    self.script, json.dumps(dict(action="restore", **backup))
                ).stdout
            )["revision"],
            self.rev,
        )
