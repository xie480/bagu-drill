<p align="center">
  <img src="assets/bagu-drill-icon-transparent.png" alt="八股陪练图标" width="144">
</p>

<h1 align="center">八股陪练</h1>

<p align="center">
  在 Codex 里用中文练技术面试。一次答一道，下一场从上次没讲清的地方继续。
</p>

<p align="center">
  <a href="#快速开始">快速开始</a> ·
  <a href="#练习模式">练习模式</a> ·
  <a href="#资料范围">资料范围</a> ·
  <a href="#常用命令">CLI 命令</a> ·
  <a href="#agent-可调用的-cli-指令">Agent CLI</a> ·
  <a href="#更新指南">更新指南</a> ·
  <a href="#常见问题">常见问题</a>
</p>

<p align="center">
  <strong><code>$bagu-drill</code></strong> 是面向国内研发岗校招、社招的 Codex Skill。告诉它你的岗位、职级和技术版本，它会按目标选题，听你用自己的话解释，再指出答对了什么、漏了什么。
</p>


主问以「问题：」开头，技术前提直接写进题目。答全就进入反馈，需要澄清时最多收到一次「追问：」。你可以随时结束复盘，也可以关掉窗口，下次在同一台电脑的其他工作区接着答。

每道主问下面都有来源，追问不重复标注。点公司名可以查看面经原帖。

> **问题：** MySQL 主从复制的基本原理是什么？
>
> **来源：** 🏢 [腾讯 · CSIG · 二面](https://www.nowcoder.com/feed/main/detail/8777fb14cf1a408c9a465456da64252d) ｜ [百度智能云 · 数据库部门 · 二面](https://www.nowcoder.com/discuss/353154936244477952)

🏢 表示面经里能查到这道题，措辞可能经过整理。同一题最多展示三篇独立原帖。🤖 AI 模拟表示自行拟题、场景变式或没有可核实的题目出处。即使某公司问过同一考点，也不会给模拟题挂上它的名字。恢复、复盘沿用出题时的标注，升级前没有逐题记录的旧题按 AI 模拟显示。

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

每次新开练习时，Skill 还会按岗位和技术栈联网查找公开面经，核实具体题目后优先用真实题。只给能定位到原帖、且符合已有考点的题标注面经来源；无法确认的题会回退为本地已核实题或 AI 模拟。恢复未完成的练习时保留原题和来源，不会重新搜索。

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
| **面试前速过** | 时间有限，优先练有明确面经出处的核心题。 |
| **从浅至深** | 从基础逐步深入，同等难度优先面经题，用模拟题补缺。 |
| **魔鬼教官** | 优先练有挑战的面经题，再用模拟场景检验边界和取舍。 |
| **弱项拷打 & 错题回顾** | 已有练习记录，优先用 AI 模拟变式复验错题和薄弱点。 |

**每题答完，想看到多少反馈？**

- **评分、分析与参考回答**　先看评分和具体得失，再看一段第一人称的面试示范。示范会讲清结论和原理，必要时举例说明边界。
- **评分与分析**　同样结合原话分析得失，留给你自己组织完整答案。
- **直接下一题**　保持答题节奏，把评分和讲解留到场末。

例如你先说“锁住叶子节点”，追答时澄清为“叶子页里的索引记录”，这点就算答对了。如果还有扣分，分析会指出具体漏了什么、哪里说错了，以及下次可以怎么说。见[完整对话示例](references/protocol.md#对话示例)。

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

完整的 Agent 调用指令见下方「Agent 可调用的 CLI 指令」章节。


## Agent 可调用的 CLI 指令

Skill 通过 <code>scripts/drill.py</code> 暴露结构化 CLI。Agent 从标准输入发送一个 JSON 对象，按 <code>action</code> 调用操作。下表按资料、练习、画像和维护阶段列出全部指令、操作类型与用途。

响应通常包含 <code>data</code>、<code>rev</code> 和 <code>next</code>。标记为**写入**的操作要同时传入最新的 <code>rev</code> 和 <code>request</code>，其中 <code>request</code> 使用上一次响应中的 <code>next</code>。请求超时后，原样重送同一请求可以安全读取已提交的结果。修订号过期时，先重新读取状态再继续。

<pre><code class="language-powershell">'{"action":"panel"}' | python -B $cli</code></pre>

<details>
<summary><strong>展开完整 CLI 指令清单</strong></summary>

### 用户库

| Action | 类型 | 功能 |
| --- | --- | --- |
| <code>init</code> | 初始化 | 首次使用时创建本机 SQLite 用户库。只建空库，不导入练习资料。 |
| <code>doctor</code> | 查询 | 检查数据库格式与完整性，并列出安装包附带的资料包。 |
| <code>backup</code> | 本机维护 | 创建一致性备份，返回备份文件名。 |
| <code>restore</code> | 本机维护 | 先检查备份；传入 <code>confirm: true</code> 后才归档当前库并恢复。 |

### 资料管理

| Action | 类型 | 功能 |
| --- | --- | --- |
| <code>seed</code> | 写入 | 从安装包的 MySQL 或 Redis 公共资料包开始接入。 |
| <code>ingest</code> | 写入 | 保存或增量更新技术栈、考查点、来源和逐点核验结果。 |
| <code>catalog</code> | 查询 | 查看指定栈与版本的资料覆盖、核验状态，或查看单个考查点。 |
| <code>material</code> | 查询 | 按资料快照标识读取原始判据和上一版资料。 |
| <code>confirm</code> | 写入 | 将用户对补充资料的确认绑定到当前资料快照。 |
| <code>reorganize</code> | 写入 | 合并重复考查点，或拆分考查范围并保留历史身份记录。 |

### 场次与答题

| Action | 类型 | 功能 |
| --- | --- | --- |
| <code>panel</code> | 查询 | 展示画像、建议、全部选项、岗位历史、未完成场次和场后待办。 |
| <code>sessions</code> | 查询 | 按时间列出历史场次、状态、技术栈和题数。 |
| <code>start</code> | 写入 | 确认配置并创建场次。 |
| <code>resume</code> | 查询 | 恢复原题、追问、待判状态或已结束场次。 |
| <code>candidate</code> | 查询 | 按模式、岗位、画像和去重条件选考点，返回可用的面经问法。 |
| <code>ask</code> | 写入 | 固定主问、题目来源与判分依据，返回题干和来源。 |
| <code>answer</code> | 写入 | 保存主答或追答原文，也可显式记录跳过主问。 |
| <code>follow</code> | 写入 | 为当前题保存一次只核验一个要点的短追问。 |
| <code>evidence</code> | 查询 | 在已有作答后读取原答、题目快照和判分材料。 |
| <code>grade</code> | 写入 | 保存逐要点评分，更新可回放画像证据。 |
| <code>end</code> | 写入 | 结束场次，立即停止出题并进入复盘。 |
| <code>recap</code> | 查询 | 按原题序读取主问、追问、原答、判定、画像和待办。 |

### 画像与复核

| Action | 类型 | 功能 |
| --- | --- | --- |
| <code>profile</code> | 查询 | 查看画像、已测覆盖、强弱项和未解决错题，或下钻查看单个考查点及原题链接。 |
| <code>pending</code> | 查询 | 列出等待复核的题次。 |
| <code>dispute</code> | 写入 | 隔离有争议的判分，避免其影响画像。 |
| <code>review</code> | 写入 | 追加复核结论或排除理由，并撤回依赖争议样本的生效规则。 |
| <code>repeat</code> | 写入 | 另存讲解后的复述，不覆盖原答案，也不作为独立掌握证据。 |
| <code>calibrate</code> | 写入 | 根据真实作答和评分理由发布可审计的证据映射与画像参数。 |
| <code>audit</code> | 查询 | 查看当前规则版本、变更样本、前后参数或撤回记录。 |

### 场后维护

| Action | 类型 | 功能 |
| --- | --- | --- |
| <code>plan</code> | 查询 | 列出本场需复查的来源、关联考查点和校准样本。 |
| <code>maintain</code> | 写入 | 保存断网待办，或提交版本核查结果并标记受影响考点。 |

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

如果恢复时提示访问被拒绝（例如错误码 13），这表示当前会话无法访问数据目录，不等同于数据库损坏。请通过 Codex 当前会话的权限设置授权该用户库目录后，重新读取原库；不要运行 `init`、改用空库或自动恢复备份。若提示“库正忙”，先等其他练习窗口完成，再重试。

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
