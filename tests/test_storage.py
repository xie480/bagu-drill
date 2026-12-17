"""使用隔离的操作系统目录和真实进程验证存储边界。"""

import os
import sqlite3
import sys
import tempfile
import unittest
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import storage as s  # noqa: E402


def change(store, q):
    """将测试请求的值写入唯一键，返回保存值。"""
    store.put("test", "key", q["value"])
    return q["value"]


def worker(folder):
    """切换工作目录后竞争同一个修订号，返回实际提交情况。"""
    os.chdir(folder)
    try:
        with s.connect() as db:
            return s.Store(db).apply(
                dict(action="put", rev=0, request=s.uid(), value=folder), change
            )["rev"]
    except s.Invalid as error:
        return str(error)


class Isolated(unittest.TestCase):
    """每个用例使用空白用户目录。"""

    def setUp(self):
        """隔离当前用户并注册环境清理。"""
        self.root = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, LOCALAPPDATA=self.root))
        with s.connect(True):
            pass


class StorageTests(Isolated):
    """覆盖共享、灾备、锁和回滚。"""

    def test_workers(self):
        """不同工作区同一版本并发请求只能成功一次。"""
        with ProcessPoolExecutor(2) as pool:
            results = list(pool.map(worker, [self.root, str(ROOT)]))
        self.assertEqual(results.count(1), 1)
        self.assertTrue(any("修订号" in str(x) for x in results))

    def test_atomic(self):
        """异常不留下记录，重送同一操作只提交一次。"""
        q = dict(action="put", rev=0, request=s.uid(), value="abc")
        with self.assertRaises(RuntimeError), s.connect() as db:
            s.Store(db).apply(q, change)
            raise RuntimeError()
        with s.connect() as db:
            store = s.Store(db)
            self.assertIsNone(store.get("test", "key"))
            self.assertEqual(store.apply(q, change), store.apply(q, change))
            self.assertEqual(s.revision(db), 1)
            with self.assertRaises(s.Invalid):
                store.apply(dict(q, value="def"), change)
            with self.assertRaises(s.Invalid), s.connect(wait=0):
                self.fail()

    def test_restore(self):
        """损坏不创建新库，恢复保留原件。"""
        with s.connect() as db:
            s.Store(db).put("test", "a", 1)
        with s.connect() as db:
            name = s.backup(db, s.location())
        s.location().write_bytes(b"broken")
        with self.assertRaises(sqlite3.DatabaseError), s.connect(True):
            self.fail()
        self.assertEqual(s.restore(name)["revision"], 0)
        result = s.restore(name, True)
        self.assertEqual(
            (s.location().parent / result["archive"] / s.location().name).read_bytes(),
            b"broken",
        )
        with s.connect() as db:
            self.assertEqual(s.Store(db).get("test", "a"), 1)

    def test_paths(self):
        """缺失或非绝对用户目录不能静默新建库。"""
        self.assertEqual(s.location(), Path(self.root) / "bagu-drill" / "drill.sqlite3")
        with (
            patch.dict(os.environ, LOCALAPPDATA="relative"),
            self.assertRaises(s.Invalid),
        ):
            s.location()
        s.location().rename(s.location().with_suffix(".bak"))
        with self.assertRaises(s.Invalid), s.connect(True):
            self.fail()

    def test_upgrade(self):
        """旧库迁移失败回滚，正常升级保留业务数据与副本。"""
        with s.connect() as db:
            db.execute("DROP INDEX by_action")
            db.execute("PRAGMA user_version=1")
            s.Store(db).put("test", "a", 5)
        with (
            patch.object(s, "MIGRATIONS", s.MIGRATIONS + (("INVALID",),)),
            self.assertRaises(sqlite3.OperationalError),
            s.connect(),
        ):
            self.fail()
        with s.connect() as db:
            self.assertEqual(s.inspect(db), len(s.MIGRATIONS))
            self.assertEqual(s.Store(db).get("test", "a"), 5)
        self.assertEqual(len(list(s.location().parent.glob("*.bak"))), 2)
