"""使用隔离的操作系统目录和真实进程验证存储边界。"""

import errno
import io
import json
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
import drill as cli  # noqa: E402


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
        # 自定义库优先级高于 LOCALAPPDATA，不能让测试继承用户库。
        os.environ.pop("BAGU_DRILL_DATA_DIR", None)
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

    def test_configured_directory(self):
        """自定义目录统一承载数据库、锁、备份和恢复。"""
        target = Path(self.root) / "custom"
        target.mkdir()
        with patch.dict(os.environ, BAGU_DRILL_DATA_DIR=str(target)):
            self.assertEqual(s.location(), target / "drill.sqlite3")
            with s.connect(True) as db:
                s.Store(db).put("test", "migration", "kept")
            with s.connect() as db:
                name = s.backup(db, s.location())
            self.assertTrue((target / "access.lock").exists())
            self.assertTrue((target / name).exists())
            with s.connect() as db:
                s.Store(db).put("test", "migration", "changed")
            s.restore(name, True)
            with s.connect() as db:
                self.assertEqual(s.Store(db).get("test", "migration"), "kept")
                self.assertEqual(s.inspect(db), len(s.MIGRATIONS))

    def test_invalid_configured_directory_does_not_fallback(self):
        """相对自定义路径直接报错，不能回到默认目录。"""
        with (
            patch.dict(os.environ, BAGU_DRILL_DATA_DIR="relative"),
            self.assertRaisesRegex(s.Invalid, "BAGU_DRILL_DATA_DIR"),
        ):
            s.location()

    def test_missing_configured_directory_does_not_initialize(self):
        """目标目录不存在时，即使 init 也不会创建或切回默认库。"""
        target = Path(self.root) / "missing"
        with patch.dict(os.environ, BAGU_DRILL_DATA_DIR=str(target)):
            with self.assertRaises(s.Invalid), s.connect(True):
                self.fail()
        self.assertFalse(target.exists())
        self.assertTrue((Path(self.root) / "bagu-drill" / "drill.sqlite3").exists())

    def test_access_denied_stage(self):
        """拒绝打开目录锁时指出权限阶段，不误报为数据库损坏。"""
        with patch.object(
            Path, "open", side_effect=PermissionError(errno.EACCES, "denied")
        ):
            with self.assertRaises(s.StorageFailure) as caught:
                with s.guard(s.location(), 0):
                    self.fail()
        self.assertEqual(caught.exception.stage, "打开并发锁 access.lock")
        self.assertEqual(caught.exception.category, s.STORAGE_PERMISSION)
        message = cli.storage_error(caught.exception)
        self.assertIn("打开并发锁 access.lock", message)
        self.assertNotIn("数据库损坏", message)

    def test_sqlite_cantopen_is_not_corruption(self):
        """缺失或无权打开的 SQLite 文件单独归类，不推断文件损坏。"""
        target = Path(self.root) / "missing.sqlite3"
        uri = target.as_uri() + "?mode=rw"
        with self.assertRaises(s.StorageFailure) as caught:
            s.open_sqlite(uri, 0, "打开 SQLite 用户库")
        self.assertEqual(caught.exception.category, s.STORAGE_OPEN)
        self.assertEqual(caught.exception.code, "SQLITE_CANTOPEN")
        message = cli.storage_error(caught.exception)
        self.assertIn("当前会话权限", message)
        self.assertIn("不要将此错误当作数据库损坏", message)

    def test_cli_reports_access_stage(self):
        """CLI 将底层权限拒绝的阶段保留在安全错误提示中。"""
        failure = s.StorageFailure(
            "打开并发锁 access.lock", s.STORAGE_PERMISSION, errno.EACCES
        )
        input_stream = io.TextIOWrapper(io.BytesIO(b'{"action":"panel"}'))
        output_bytes = io.BytesIO()
        output_stream = io.TextIOWrapper(output_bytes, encoding="utf-8")
        with (
            patch.object(sys, "stdin", input_stream),
            patch.object(sys, "stdout", output_stream),
            patch.object(cli, "execute", side_effect=failure),
        ):
            result = cli.main()
            output_stream.flush()
        body = json.loads(output_bytes.getvalue().decode("utf-8"))
        self.assertEqual(result, 1)
        self.assertIn("阶段：打开并发锁 access.lock", body["error"])
        self.assertNotIn("数据库损坏", body["error"])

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
