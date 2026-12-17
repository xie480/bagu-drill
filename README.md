# 八股陪练 · bagu-drill

在 Codex 里逐题练习中文技术面试。关掉窗口后，下次可以在另一个工作区接着答。题目、原答和评分依据保存在当前 Windows 用户的 SQLite 库里。

## 安装和第一场

需要 Python 3.11 或更高版本、带 SQLite JSON 支持的标准库和可执行本地 Python 的 Codex。新栈核验和场后检查还需要 Codex 联网。用 PowerShell 在仓库根目录执行以下命令。

```powershell
python -B install.py
```

安装到 `$env:CODEX_HOME\skills\bagu-drill`，未设置时使用 `$HOME\.codex\skills\bagu-drill`。同名目录已存在会停止。安装程序只复制 SKILL.md、agents、references、scripts 和 resources 中的分发文件。它不会初始化用户库。更新时先核对同名目录和本地修改，保留旧安装副本，再向空目标安装。

新开 Codex 会话，输入下面这句话。

> $bagu-drill 第一次使用，请初始化本地库。我准备校招 Java 后端，应届，练 MySQL 8.4，从浅至深，评分、分析与参考回答。

查看画像、建议和可选项。核对版本和岗位资料，告诉它是否还要补充。确认后一次只会收到一个主问题。可以随时说“结束这场，按顺序复盘”，或下次说“恢复上次的八股陪练”。已掌握的考点默认跳过，可以明确要求复测。要换栈或切换模式，先结束本场。

- 面试前速过优先有独立面经支持的核心点。从浅至深按作答调整难度。魔鬼教官只练挑战条件。弱项拷打 & 错题回顾只取历史弱项和待复验错题。
- “直接下一题”隐藏即时评分。“评分与分析”省略示范答案。三种回复都留存评分并在场末复盘。
- 首次作答仍有 0–5 分，缺少可靠校准时画像维持待验证。有效错误可以先进入错题。猜对、讲解后复述和争议不会增加掌握贡献。

## 资料范围

[MySQL 8.4](resources/mysql.json) 包含 14 个领域、24 个去重考查点。后端校招有 21 个、后端社招有 18 个，两者有交集。另有数据库运维校招的外键点。主要领域的选择和逐点来源索引见 [架构文档](doc/ARCHITECTURE.md)。[Redis 7.0](resources/redis.json) 提供社招后端 AOF 的接入实例。两者都只含公开资料，不带用户数据、题库数据库或已校准数值。

岗位、场景或版本不符时，请求“按我的目标接入并核验这个栈”。Codex 需打开面经和官方原文，按 [双来源规则](references/material.md) 增量接入。代码能验证字段、范围与关联，原文语义和独立性仍需 Agent 核实。公开帖子是个人陈述，不能据此推断招聘频率或公司背书。

## 本机维护

默认库为 `%LOCALAPPDATA%\bagu-drill\drill.sqlite3`。备份与归档留在同一用户目录。库和备份含原始作答，未另做应用层加密。请限制该目录访问，不要放在同步盘、公共目录或仓库。Codex 会读取当前任务所需内容进行推理，联网查询只应包含泛化岗位和公开技术关键词。

以下命令在 PowerShell 7 运行。CLI 接收一个 UTF-8 JSON 请求。正常使用时由 Codex 代为调用。

```powershell
$homeDir = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$cli = Join-Path $homeDir 'skills/bagu-drill/scripts/drill.py'
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
'{"action":"doctor"}' | python -B $cli
'{"action":"backup"}' | python -B $cli
```

只有确认首次使用时才传 `{"action":"init"}`。找不到旧库时先检查用户、目录权限和备份。锁冲突、空间不足或损坏时停止推进，先回读，勿删除原件。用 `{"action":"restore","name":"实际备份名.bak"}` 预检副本的版本、修订号和最近提交时间。确认能接受备份后新增记录的损失，关闭其他访问者，再加 `"confirm":true` 执行恢复。原库归档目录名由 archive 返回。恢复后执行 doctor、panel 和 sessions 核对最近数据。

[调用协议](references/protocol.md) 说明如何保存原答与恢复题次。[复核与维护](references/maintenance.md) 说明如何撤回争议、重算画像和接续断网核查。版本只精确匹配，不把 8.4 的判据外推给 8.0。

## 开发验证

```powershell
python -B -m unittest discover -s tests -v
ruff check --no-cache install.py scripts tests
ruff format --check --no-cache install.py scripts tests
```

测试使用系统临时目录下的独立 Windows 用户根，运行前可把 TMP 和 TEMP 指向已有的隔离目录。Ruff 仅作开发检查。真实发现可用独立 CODEX_HOME 安装后查询 Codex app-server 的 skills/list，核对两个工作区条目的路径和 enabled。手动验证时也要将 LOCALAPPDATA 指向隔离目录。运行时无第三方 Python 包依赖。
