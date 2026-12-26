"""用户库和事务边界。只允许本进程登记的操作访问本地事实。"""

import hashlib
import json
import os
import shutil
import sqlite3
import stat
import time
import uuid
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path

WAIT_SECONDS = 3
APP_ID = 0x42414755
STORAGE_PERMISSION = "permission"
STORAGE_OPEN = "open"
MIGRATIONS = (
    (
        "CREATE TABLE records(kind TEXT, id TEXT, body TEXT NOT NULL CHECK(json_valid(body)), PRIMARY KEY(kind,id)) WITHOUT ROWID",
        "CREATE TABLE receipts(seq INTEGER PRIMARY KEY, request TEXT UNIQUE NOT NULL, digest TEXT NOT NULL, action TEXT NOT NULL, at TEXT NOT NULL, result TEXT NOT NULL CHECK(json_valid(result)))",
    ),
    ("CREATE INDEX by_action ON receipts(action,seq)",),
)


class Invalid(ValueError):
    """可安全展示的业务错误，不包含作答或系统路径。"""


class StorageFailure(RuntimeError):
    """保留用户库失败阶段和类别，供 CLI 与业务错误、数据损坏区分。"""

    def __init__(self, stage, category, code):
        """保存安全可展示的失败阶段、类别和操作系统或 SQLite 错误码。"""
        self.stage = stage
        self.category = category
        self.code = code
        super().__init__(f"{stage}: {code}")


def require(ok, message):
    """检查调用条件，条件不满足时抛出指定的业务错误。"""
    if not ok:
        raise Invalid(message)


def fields(obj, *names):
    """要求对象包含指定的非空文本字段，保留输入原文。"""
    require(
        isinstance(obj, dict)
        and all(isinstance(obj.get(n), str) and obj[n].strip() for n in names),
        "缺少有效字段 " + ",".join(names),
    )


def uid():
    """返回新实体或操作的稳定随机标识。"""
    return uuid.uuid4().hex


def now():
    """返回审计用 UTC 时间。"""
    return datetime.now(timezone.utc).isoformat()


def encode(value):
    """将业务值编码为稳定 JSON，拒绝非有限数。"""
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)


def digest(value):
    """返回结构化值的内容指纹。"""
    return hashlib.sha256(encode(value).encode()).hexdigest()


def location():
    """解析配置的用户库目录；未配置时沿用旧的 LOCALAPPDATA 位置。"""
    configured = os.environ.get("BAGU_DRILL_DATA_DIR")
    if configured is not None:
        root = Path(configured)
        require(root.is_absolute(), "BAGU_DRILL_DATA_DIR 必须是有效的绝对路径")
        return root / "drill.sqlite3"
    root = Path(os.environ.get("LOCALAPPDATA", ""))
    require(root.is_absolute(), "请检查 LOCALAPPDATA 和当前用户权限")
    return root / "bagu-drill" / "drill.sqlite3"


def open_sqlite(uri, wait, stage):
    """在指定操作阶段打开 SQLite，并将无法访问与库内容错误区分。"""
    try:
        return sqlite3.connect(uri, uri=True, timeout=wait)
    except PermissionError as exc:
        raise StorageFailure(stage, STORAGE_PERMISSION, exc.errno) from exc
    except sqlite3.OperationalError as exc:
        if getattr(exc, "sqlite_errorname", None) == "SQLITE_CANTOPEN":
            raise StorageFailure(stage, STORAGE_OPEN, exc.sqlite_errorname) from exc
        raise


@contextmanager
def guard(path, wait):
    """限时占用同目录维护锁，使恢复切换与普通访问互斥。"""
    try:
        lock_file = (path.parent / "access.lock").open("a+b")
    except PermissionError as exc:
        raise StorageFailure(
            "打开并发锁 access.lock", STORAGE_PERMISSION, exc.errno
        ) from exc
    with lock_file as lock:
        end = time.monotonic() + wait
        lock.seek(0)
        while True:
            try:
                if os.name == "nt":
                    import msvcrt

                    msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl

                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except (PermissionError, BlockingIOError):
                require(time.monotonic() < end, "用户库正忙，未提交，请稍后回读")
                time.sleep(0.05)
        yield


def check_links(db):
    """检查文档间业务外键，拒绝题序、资料、规则与作答引用断裂的副本。"""
    store = Store(db)
    sessions = store.all("session")
    turns = store.all("turn")
    materials = store.all("material")
    rules = store.all("rule")
    issue = "用户库业务引用损坏，请保全原件并核对备份"
    listed = []
    for sid, session in sessions.items():
        for tid in session["turns"]:
            require(tid in turns and turns[tid]["sid"] == sid, issue)
            listed.append(tid)
    require(len(listed) == len(turns) and set(listed) == turns.keys(), issue)
    for t in turns.values():
        require(t["material"] == materials.get(t["material"]["snapshot"]), issue)
        require(not t["grades"] or t["answers"], issue)
        require(not t["rule"] or t["rule"] in rules, issue)
        require(not t["parent"] or t["parent"] in turns, issue)
    for catalog in store.all("catalog").values():
        for p in catalog.values():
            require(materials.get(p["snapshot"]) == p, issue)
    for rule in rules.values():
        require(rule["samples"].keys() <= turns.keys(), issue)
    for policy in store.all("policy").values():
        require(set(policy.values()) <= rules.keys(), issue)
    for slot in ("active", "finishing"):
        sid = store.get("state", slot)
        require(not sid or sid in sessions, issue)


def inspect(db, links=True):
    """检查应用身份、存储版本、表和完整性，返回当前格式号。"""
    version = db.execute("PRAGMA user_version").fetchone()[0]
    require(
        db.execute("PRAGMA application_id").fetchone()[0] == APP_ID and version > 0,
        "非有效陪练库，请检查备份",
    )
    require(version <= len(MIGRATIONS), "请升级 Skill，禁止降级数据库")
    require(
        db.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
        and not db.execute("PRAGMA foreign_key_check").fetchall(),
        "数据库损坏，请保留原件并检查备份",
    )
    db.execute("SELECT kind,id,body FROM records LIMIT 0")
    db.execute("SELECT seq,request,digest,action,at,result FROM receipts LIMIT 0")
    if links:
        check_links(db)
    return version


def backup(db, path):
    """从已打开的库生成独立一致副本，校验后返回文件名。"""
    name = uid() + ".bak"
    dest = path.with_name(name)
    check_links(db)
    with closing(
        open_sqlite(dest.as_uri() + "?mode=rwc", WAIT_SECONDS, "创建备份")
    ) as copy:
        db.backup(copy)
        inspect(copy)
    return name


def restore(name, confirm=False):
    """检查指定的私有副本，确认后保全旧库并切换到已检查的新文件。"""
    path = location()
    require(
        isinstance(name, str)
        and Path(name).name == name
        and name.endswith(".bak")
        and name[:-4].isalnum(),
        "备份名无效",
    )
    with guard(path, WAIT_SECONDS):
        source = path.with_name(name)
        require(not source.is_symlink(), "不接受链接备份")
        with closing(
            open_sqlite(source.as_uri() + "?mode=ro", WAIT_SECONDS, "读取恢复备份")
        ) as db:
            report = {
                "schema": inspect(db),
                "revision": revision(db),
                "latest": db.execute(
                    "SELECT at FROM receipts ORDER BY seq DESC LIMIT 1"
                ).fetchone(),
            }
            if confirm is not True:
                return report
            temp = path.with_name(uid() + ".new")
            with closing(
                open_sqlite(temp.as_uri() + "?mode=rwc", WAIT_SECONDS, "创建恢复临时库")
            ) as copy:
                db.backup(copy)
                inspect(copy)
        archive = path.parent / uid()
        archive.mkdir()
        if path.exists():
            shutil.copy2(path, archive / path.name)
        for suffix in ("-journal", "-wal", "-shm"):
            side = path.with_name(path.name + suffix)
            if side.exists():
                side.rename(archive / side.name)
        temp.replace(path)
        return dict(report, archive=archive.name)


def migrate(db, path, version):
    """按旧格式升级，迁移和版本登记共同提交，失败回滚。"""
    if version == len(MIGRATIONS):
        return
    if version:
        backup(db, path)
    with db:
        db.execute("BEGIN IMMEDIATE")
        db.execute(f"PRAGMA application_id={APP_ID}")
        for step in range(version, len(MIGRATIONS)):
            for sql in MIGRATIONS[step]:
                db.execute(sql)
            db.execute(f"PRAGMA user_version={step + 1}")
        inspect(db)


@contextmanager
def connect(init=False, wait=WAIT_SECONDS):
    """仅显式初始化可创建用户库，提供短事务连接，异常自动回滚。"""
    path = location()
    # 自定义路径可能拼错或卷未挂载，只有默认目录允许自动创建。
    if init and "BAGU_DRILL_DATA_DIR" not in os.environ:
        try:
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        except PermissionError as exc:
            raise StorageFailure(
                "创建用户数据目录", STORAGE_PERMISSION, exc.errno
            ) from exc
    try:
        parent_stat = path.parent.stat()
    except PermissionError as exc:
        raise StorageFailure("检查用户数据目录", STORAGE_PERMISSION, exc.errno) from exc
    except FileNotFoundError:
        raise Invalid("用户目录不存在，请确认首次使用或恢复备份") from None
    require(
        stat.S_ISDIR(parent_stat.st_mode),
        "用户目录不存在，请确认首次使用或恢复备份",
    )
    with guard(path, wait):
        try:
            path.stat()
            fresh = False
        except FileNotFoundError:
            fresh = True
        except PermissionError as exc:
            raise StorageFailure(
                "检查 SQLite 用户库", STORAGE_PERMISSION, exc.errno
            ) from exc
        require(
            not fresh
            or (
                init and not any(p.name != "access.lock" for p in path.parent.iterdir())
            ),
            "数据库缺失，请核查或恢复，首次使用请 init",
        )
        with closing(
            open_sqlite(
                path.as_uri() + ("?mode=rwc" if fresh else "?mode=rw"),
                wait,
                "打开 SQLite 用户库",
            )
        ) as db:
            db.execute("PRAGMA foreign_keys=ON")
            migrate(db, path, 0 if fresh else inspect(db, links=False))
            with db:
                db.execute("BEGIN")
                yield db


def revision(db):
    """读取最后一次提交的流水号。"""
    return db.execute("SELECT coalesce(max(seq),0) FROM receipts").fetchone()[0]


class Store:
    """按实体分区保存 JSON 文档，所有业务变更共用操作回执和事务。"""

    def __init__(self, db):
        """绑定本次事务的数据库连接。"""
        self.db = db

    def get(self, kind, key, default=None):
        """按种类和标识读取文档，缺失时返回调用方指定值。"""
        row = self.db.execute(
            "SELECT body FROM records WHERE kind=? AND id=?", (kind, key)
        ).fetchone()
        return json.loads(row[0]) if row else default

    def all(self, kind):
        """读取同类文档并按标识索引。"""
        return {
            k: json.loads(v)
            for k, v in self.db.execute(
                "SELECT id,body FROM records WHERE kind=?", (kind,)
            )
        }

    def put(self, kind, key, value):
        """在当前事务内写入指定文档。"""
        self.db.execute(
            "INSERT INTO records VALUES(?,?,?) ON CONFLICT(kind,id) DO UPDATE SET body=excluded.body",
            (kind, key, encode(value)),
        )

    def apply(self, q, handler):
        """核对请求标识和修订号，原子保存处理结果；重送只回读。"""
        fields(q, "request", "action")
        key = q["request"]
        fingerprint = digest(q)
        old = self.db.execute(
            "SELECT digest,result FROM receipts WHERE request=?", (key,)
        ).fetchone()
        if old:
            require(old[0] == fingerprint, "操作标识重复且内容不同")
            return json.loads(old[1])
        seq = revision(self.db)
        require(
            type(q.get("rev")) is int and q["rev"] == seq, "修订号已变化，请回读进度"
        )
        result = {"rev": seq + 1, "data": handler(self, q)}
        self.db.execute(
            "INSERT INTO receipts VALUES(?,?,?,?,?,?)",
            (seq + 1, key, fingerprint, q["action"], now(), encode(result)),
        )
        return result
