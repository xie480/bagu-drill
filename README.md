<h1 align="center">八股陪练</h1>

<p align="center">
  在 Codex 里用中文练技术面试。一次答一道，下一场从上次没讲清的地方继续。
</p>

<p align="center">
  <a href="#快速开始">快速开始</a> ·
  <a href="#练习模式">练习模式</a> ·
  <a href="#资料范围">资料范围</a> ·
  <a href="#常用命令">CLI 命令</a> ·
  <a href="#更新指南">更新指南</a> ·
  <a href="#常见问题">常见问题</a>
</p>

**`$bagu-drill`** 是面向国内研发岗校招、社招的 Codex Skill。告诉它你的岗位、职级和技术版本，它会按目标选题，听你用自己的话解释，再指出答对了什么、漏了什么。


同一道题最多追问一次。你可以随时结束复盘，也可以关掉窗口，下次在同一台电脑的其他工作区接着答。

## 快速开始

以下步骤适用于 **Windows · PowerShell 7 · Python 3.11+**。Codex 需要能运行本地 Python。运行时只用标准库，无需 `pip install` 或单独启动数据库。

### 1. 安装 Skill

如果已安装 Git，在存放源码的目录打开 PowerShell，运行下面三行命令。

```powershell
git clone https://github.com/xie480/bagu-drill.git
Set-Location bagu-drill
python -B install.py
```

没有 Git 也可以[下载 ZIP](https://github.com/xie480/bagu-drill/archive/refs/heads/main.zip)，解压后在包含 `install.py` 的目录运行最后一行。

安装成功会打印安装路径。默认是 `$HOME\.codex\skills\bagu-drill`，设置了 `CODEX_HOME` 时则安装到该目录的 `skills\bagu-drill`。已有同名目录时安装器会停止，请看[更新指南](#更新指南)。

### 2. 开始第一场

**新开一个 Codex 会话**，在聊天框里发送下面这段话。安装后可以在任意工作区使用。

```text
$bagu-drill 第一次使用，请初始化本地库。
我是应届生，准备校招 Java 后端，想练 MySQL 8.4。
从浅至深，每题给我评分、分析与参考回答。
```

Codex 会展示当前进度和可选模式，核对你要练的资料。确认范围合适后，回复「不用补充，开始吧」，就能收到第一题。

### 3. 复盘或下次继续

| 你想做什么 | 在 Codex 里这样说 |
| --- | --- |
| 结束今天的练习 | 结束这场，按题序复盘，指出我漏掉的关键条件。 |
| 换窗口继续 | `$bagu-drill` 恢复上次没答完的练习。 |
| 针对错题再练 | `$bagu-drill` 用不同场景考我上次答错的 MySQL 知识点。 |
| 对判分有疑问 | 这题的版本条件可能不对，先标为待复核，帮我查原文。 |

## 练习模式

每场选一个技术栈、一种练习模式和一种回复方式。没有固定题数。想换栈或切换模式时，先结束当前场次。

| 模式 | 适合什么时候用 |
| --- | --- |
| **面试前速过** | 时间有限，先过一遍有岗位面经支持的核心考点。 |
| **从浅至深** | 第一次系统复习，从基础原理开始，根据回答逐步深入。 |
| **魔鬼教官** | 基础已经熟悉，想在条件变化、边界情况和实际取舍上检验自己。 |
| **弱项拷打 & 错题回顾** | 已有练习记录，想换个问法复验错题和薄弱点。 |

**每题答完，想看到多少反馈？**

- **评分、分析与参考回答**　看得失，再听一段适合面试时说的回答。
- **评分与分析**　知道漏了什么，自己重新组织答案。
- **直接下一题**　保持答题节奏，把评分和讲解留到场末。

三种方式都会保存原答和判分理由。复盘时可以分别查看主答、追答和未答题。

## 资料范围

| 随附资料 | 可练范围 |
| --- | --- |
| [MySQL 8.4](resources/mysql.json) | 14 个领域、24 个考查点。后端校招可练 21 个，后端社招可练 18 个，两者有重叠。 |
| [Redis 7.0](resources/redis.json) | 社招后端的 AOF 持久化示例，仅覆盖这一个考查点。 |

考查点可以有多种问法。面经用来判断岗位会问什么，官方文档、规范或版本化源码用来判断答案是否成立。你可以查看 [MySQL 逐点来源清单](doc/ARCHITECTURE.md#mysql-84-首版覆盖清单)。

**想练其他技术栈或版本？** 直接在 Codex 里提出目标，无需改代码。

```text
$bagu-drill 我准备社招中级后端，想练 PostgreSQL 16。
请联网核对面经和官方资料，先告诉我能练哪些考点。
```

新资料接入和场后版本核查需要联网。缺少可靠依据的点会标为待核验。已确认的版本变化只影响相关考点，历史作答仍可回查。

## 常用命令

日常练习直接用对话即可。需要检查安装、查看进度或备份时，可以在 **PowerShell 7** 里调用 CLI。每次通过标准输入传一个 UTF-8 JSON 对象。

先在当前终端设置脚本路径，后面的命令共用 `$cli`。

```powershell
$codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$cli = Join-Path $codexHome 'skills/bagu-drill/scripts/drill.py'
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
Test-Path -LiteralPath $cli
```

返回 `True` 表示脚本已安装。**仅首次使用、还没有练习库时**，可以手动初始化。如果已经在 Codex 里开过场，请跳过这一步。

```powershell
'{"action":"init"}' | python -B $cli
```

初始化后，按需复制其中一行。

```powershell
# 检查数据库完整性和随附资料包
'{"action":"doctor"}' | python -B $cli

# 查看各栈进度、未完场次和场后待办
'{"action":"panel"}' | python -B $cli

# 查看历史场次
'{"action":"sessions"}' | python -B $cli

# 查看已接入的 MySQL 8.4 画像
'{"action":"profile","stack":"MySQL","version":"8.4"}' | python -B $cli

# 创建一致性备份，记下返回的 data.name
'{"action":"backup"}' | python -B $cli
```

<details>
<summary><strong>查看全部 CLI 操作</strong></summary>

| 用途 | action |
| --- | --- |
| 用户库 | `init` · `doctor` · `backup` · `restore` |
| 资料接入 | `seed` · `ingest` · `catalog` · `material` · `confirm` · `reorganize` |
| 场次管理 | `panel` · `sessions` · `start` · `resume` · `end` · `recap` |
| 提问与判分 | `candidate` · `ask` · `answer` · `follow` · `evidence` · `grade` |
| 争议与复述 | `pending` · `dispute` · `review` · `repeat` |
| 画像与维护 | `profile` · `plan` · `maintain` · `calibrate` · `audit` |

`init` 只建空库。导入、开场、作答等业务写入还需要最新的 `rev` 和唯一的 `request`。建议交给 Codex 调用。自行接入时请看[调用协议](references/protocol.md)、[资料核验](references/material.md)和[场后维护](references/maintenance.md)。

</details>

## 更新指南

安装器会复制一份 Skill 到 Codex 目录。**只更新源码不会改变已安装的版本。** 练习记录单独保存在本机用户目录，更新 Skill 时无需重建数据库。

1. **备份练习记录。** 已有练习库时，先运行上面的 `backup`，确认拿到备份文件名。暂停使用该 Skill。
2. **获取新版源码。** 在原仓库目录运行 `git pull --ff-only`。如果最初用 ZIP 安装，请重新下载并解压到新目录。
3. **保留旧版。** 找到安装时打印的 `bagu-drill` 目录，核对本地修改后，把这个目录移到 `skills` 之外留作备份。不要移动整个 `skills` 目录或用户数据库。
4. **重新安装。** 在新版源码目录运行 `python -B install.py`。新开 Codex 会话，让它查看历史场次，确认原有进度可读。

如果只想更新某个技术栈的考点，直接让 Codex 核对该版本的资料并增量补充即可。

## 常见问题

<details>
<summary><strong>安装后找不到 $bagu-drill 怎么办？</strong></summary>

先新开会话，再用[常用命令](#常用命令)里的 `Test-Path` 检查脚本路径。确认安装终端和 Codex 使用同一个 Windows 用户、同一个 `CODEX_HOME`，并且安装目录里有 `SKILL.md`。

</details>

<details>
<summary><strong>拿了满分，为什么还显示“待验证”？</strong></summary>

0–5 分评价的是这一次回答。掌握状态还要结合多次独立作答和经真实样本校准的规则。证据不足时会保留“待验证”。猜对、刚听完讲解就复述，都不会直接计为掌握。争议题在复核前不计入画像。

</details>

<details>
<summary><strong>练习记录存在哪里？换工作区会丢吗？</strong></summary>

同一台电脑、同一个 Windows 用户的各个工作区共享 `%LOCALAPPDATA%\bagu-drill\drill.sqlite3`。如果历史突然消失，先核对用户、目录和访问权限，不要直接初始化新库。

数据库和备份含原始作答，未做额外的应用层加密。请勿上传或放进公共仓库。Codex 会读取判分、复盘所需的内容。Skill 要求联网检索只使用公开技术关键词和泛化岗位信息。

</details>

<details>
<summary><strong>如何从备份恢复？</strong></summary>

先按[常用命令](#常用命令)设置 `$cli`，将示例文件名换成备份返回的 `data.name`。下面的命令只预检备份。

```powershell
'{"action":"restore","name":"实际备份名.bak"}' | python -B $cli
```

核对 `schema`、`revision` 和 `latest`。**恢复会把当前库切换到备份时的状态，之后新增的记录不会出现在恢复后的库里。** 确认接受后，关闭其他访问该库的进程，在同一 JSON 对象中增加 `"confirm":true` 再执行。原库归档目录名由 `archive` 返回。最后用 `doctor` 和 `sessions` 检查结果。

</details>

<details>
<summary><strong>如何在本地运行测试？</strong></summary>

在源码根目录执行。测试使用临时目录隔离用户数据，Ruff 仅用于开发检查。

```powershell
python -B -m unittest discover -s tests -v
ruff check --no-cache install.py scripts tests
ruff format --check --no-cache install.py scripts tests
```

</details>

---

[Skill 工作流](SKILL.md) · [调用协议](references/protocol.md) · [架构与数据设计](doc/ARCHITECTURE.md) · [产品需求](doc/PRD.md)
