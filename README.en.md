<p align="center">
  <img src="assets/bagu-drill-icon-transparent.png" alt="bagu-drill icon" width="144">
</p>

<h1 align="center">bagu-drill · Technical Interview Practice</h1>

<p align="center"><a href="README.md">简体中文</a> | <strong>English</strong></p>

<p align="center">
  Practice technical interviews in Chinese with Codex. Answer one question at a time, and pick up next time where you left off.
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="#practice-modes">Practice modes</a> ·
  <a href="#material-coverage">Material coverage</a> ·
  <a href="#common-commands">CLI commands</a> ·
  <a href="#agent-callable-cli-actions">Agent CLI</a> ·
  <a href="#update-guide">Update guide</a> ·
  <a href="#faq">FAQ</a>
</p>

<p align="center">
  <strong><code>$bagu-drill</code></strong> is a Codex Skill for technical interviews in mainland China's software engineering job market, covering both campus and experienced hiring. Tell it your target role, level, and technology version; it selects questions accordingly, listens to your explanation in your own words, and identifies what was right or missing.
</p>

Main questions begin with “问题：” (Question), with technical assumptions included directly in the prompt. A complete answer receives feedback immediately; when clarification is needed, you receive at most one “追问：” (Follow-up question). You can end for a review at any time or close the window and resume later from another workspace on the same computer.

Every main question displays its source; follow-ups do not repeat it. Click the company name to view the original interview experience post.

> **Question:** What are the basic principles of MySQL primary-replica replication?
>
> **Source:** 🏢 [Tencent · CSIG · Round 2](https://www.nowcoder.com/feed/main/detail/8777fb14cf1a408c9a465456da64252d) ｜ [Baidu AI Cloud · Database Department · Round 2](https://www.nowcoder.com/discuss/353154936244477952)

🏢 indicates that the question can be found in interview experience reports, though the wording may have been edited. At most three independent original posts are shown for one question. 🤖 AI simulation indicates an independently written question, a scenario variant, or a question without a verifiable source. Even if a company asked about the same concept, its name will not be attached to a simulated question. Resumes and recaps retain the original attribution; older questions without per-question records from before upgrades are displayed as AI simulation.

## Quick start

### Before first use: authorize the practice database directory

By default, the practice database is stored at `%LOCALAPPDATA%\bagu-drill\drill.sqlite3`. To use a different location, set a Windows user-level environment variable in PowerShell:

```powershell
New-Item -ItemType Directory -Force -Path 'D:\BaguDrillData' | Out-Null
[Environment]::SetEnvironmentVariable('BAGU_DRILL_DATA_DIR', 'D:\BaguDrillData', 'User')
```

After setting the variable, **fully exit and restart Codex/Work** before initializing or using the Skill. The variable specifies a storage location only; it does not grant Work file-access permission. The current local Work task must still be able to reach the directory. If the session lacks access, the Skill reports the error explicitly and preserves the original database; it will not fall back to the default or create an empty database. Existing installations without the variable continue using `%LOCALAPPDATA%\bagu-drill`.

Users with existing practice records should follow the migration steps below before using a new directory. Close all Codex/Work windows accessing the practice database during migration.

The following steps are for **Windows · PowerShell 7 · Python 3.11+**. Codex needs local Python access. Runtime uses only the standard library; there is no `pip install` or separate database server.

### 1. Install the Skill

If Git is installed, open PowerShell in the directory where you keep source code and run these three commands:

```powershell
git clone https://github.com/xie480/bagu-drill.git
Set-Location bagu-drill
python -B install.py
```

Without Git, [download the ZIP](https://github.com/xie480/bagu-drill/archive/refs/heads/main.zip), extract it, and run the last command from the directory containing `install.py`.

Upon successful installation, the installer prints its path. The default is `$HOME\.codex\skills\bagu-drill`; when `CODEX_HOME` is set, it installs into that directory's `skills\bagu-drill`. If a directory with the same name exists, the installer stops; see the [update guide](#update-guide).

### 2. Begin your first session

**Start a new Codex session** and send the following prompt. After installation, the Skill is available from any workspace.

```text
$bagu-drill This is my first time. Initialize the local database.
I'm a new graduate preparing for Java backend campus recruitment, focusing on MySQL 8.4.
Progress from fundamentals to advanced questions, with scores, analysis, and reference answers for each.
```

Codex shows current progress and available modes, checking the material you wish to practice. Once the scope is correct, reply “No additions needed; let's begin” to receive the first question.

For each new session, the Skill also searches public interview reports online according to your role and stack, verifying specific questions and prioritizing genuine ones. It attributes interview reports only to questions traceable to original posts and matching existing assessment topics. Unconfirmed questions fall back to verified local questions or AI simulation. Resuming an unfinished session preserves the original questions and sources without searching again.

### 3. Review or continue later

| Your goal | Say this in Codex |
| --- | --- |
| Finish today's practice | End this session, recap in order, and point out the important conditions I missed. |
| Continue in another window | `$bagu-drill` Resume the unfinished session. |
| Revisit incorrect answers | `$bagu-drill` Test the MySQL topics I got wrong last time using different scenarios. |
| Dispute a score | This question's version assumptions may be incorrect. Mark it for review and check the original sources. |

## Practice modes

Each session chooses one technology stack, one practice mode, and one feedback style. There is no fixed question count. End the current session before changing stack or mode.

| Mode | When to use |
| --- | --- |
| **Quick pre-interview review (面试前速过)** | Limited time; prioritize core questions with explicit interview-report sources. |
| **Fundamentals to advanced (从浅至深)** | Progress from basics, prioritizing sourced interview questions at equal difficulty, filling gaps with simulated questions. |
| **Tough interviewer (魔鬼教官)** | Lead with challenging sourced questions, then test boundaries and trade-offs with simulated scenarios. |
| **Weak areas & mistake review (弱项拷打 & 错题回顾)** | When prior practice exists, prioritize AI-simulated variants to retest weaknesses and mistakes. |

**How much feedback do you want after each question?**

- **Score, analysis, and reference answer:** First see the score and specific strengths or omissions, then a first-person sample interview answer explaining conclusions and principles, with examples of boundaries when needed.
- **Score and analysis:** Analyze strengths and gaps using your original words, leaving you to organize a complete answer.
- **Next question directly:** Maintain momentum and defer scores and explanations to the session recap.

For example, if you first say “lock the leaf nodes” and clarify in the follow-up that you mean “index records inside leaf pages,” that point counts as correct. Any remaining deduction identifies exactly what you missed or misstated and how to improve next time. See the [full dialogue example](references/protocol.md#对话示例).

All three options save the original answer and scoring rationale. Review can show main answers, follow-up answers, and unanswered questions separately.

## Material coverage

| Included materials | Available coverage |
| --- | --- |
| [MySQL 8.4](resources/mysql.json) | 14 areas and 24 assessment topics; 21 for new graduates targeting backend roles and 18 for experienced backend roles, with overlap. |
| [Redis 7.0](resources/redis.json) | 32 topics: encoding, threading, persistence, caching, failover, cluster slot migration, locks, batching, and troubleshooting. |
| [MQ fundamentals](resources/mq.json) | 12 topics: models, traffic smoothing, reliability, idempotency, ordering, retry, backlog, Outbox, and disaster recovery. |
| [RocketMQ 5.x](resources/rocketmq.json) | 10 topics: routing, file indexing, acknowledgments, transactions, FIFO, delays, consumption, and replication. |
| [Kafka 3.8](resources/kafka.json) | 10 topics: partitions, replication, ISR, ACKs, offsets, rebalancing, idempotency, transactions, and log cleanup. |
| [RabbitMQ 4.1](resources/rabbitmq.json) | 9 topics: AMQP routing, acknowledgments, durability, prefetch, TTL, dead letters, and quorum queues. |

The last five packs contain 73 topics in total, available for both campus and experienced backend hiring. Original interview posts are used only when the role and scenario match. By topic, 27 have related interview reports, including 8 with directly attributable question wording. The others use AI simulation. Technical evidence can be traced back through the rubric and sources in each JSON file. Counts describe the current included materials, not market frequency.

For example, enter “$bagu-drill, Java backend experienced hire, mid-level, Kafka 3.8 only, fundamentals to advanced, score and analysis.” For cross-product design questions, specify “MQ fundamentals.” The four message-queue practice areas track progress independently. Say “pause” to preserve the session, or “end and recap” to finish it. Recaps start with lost points and suggestions; request the full record to check each question individually.

A topic can have several question wordings. Interview reports indicate what roles may be asked; official documentation, specifications, or versioned source code establish whether answers are technically valid. See the [MySQL per-topic source list](doc/ARCHITECTURE.md#mysql-84-首版覆盖清单).

**Want to practice another stack or version?** Specify the goal directly in Codex, with no code changes.

```text
$bagu-drill I'm preparing for a mid-level backend experienced-hire interview and want to practice PostgreSQL 16.
Verify interview reports and official materials online first, then tell me what topics are available to practice.
```

Adding materials and post-session version verification require internet access. Topics lacking reliable evidence are marked pending verification. Confirmed version changes affect only relevant topics; historical answers remain available.

## Common commands

Daily practice can be done through conversation. For installation checks, progress, or backups, use the CLI from **PowerShell 7**. Pass one UTF-8 JSON object through standard input for each invocation.

First set the script path in the current terminal; subsequent commands share `$cli`.

```powershell
$codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$cli = Join-Path $codexHome 'skills/bagu-drill/scripts/drill.py'
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
Test-Path -LiteralPath $cli
```

A return value of `True` indicates the script is installed. **Only for first-time use without a practice database**, initialize manually. If you have already started a session in Codex, skip this step.

```powershell
'{"action":"init"}' | python -B $cli
```

After initialization, run whichever commands you need.

```powershell
# Check database integrity and included material packs
'{"action":"doctor"}' | python -B $cli

# View stack progress, unfinished sessions, and post-session tasks
'{"action":"panel"}' | python -B $cli

# View session history
'{"action":"sessions"}' | python -B $cli

# View the imported MySQL 8.4 profile
'{"action":"profile","stack":"MySQL","version":"8.4"}' | python -B $cli

# Create a consistent backup and record the returned data.name
'{"action":"backup"}' | python -B $cli
```

See the complete agent-callable CLI actions below.

## Agent-callable CLI actions

The Skill exposes a structured CLI through <code>scripts/drill.py</code>. Agents send one JSON object through standard input and invoke operations by <code>action</code>. The tables list all actions, operation types, and purposes by materials, practice, profile, and maintenance stages.

Responses generally contain <code>data</code>, <code>rev</code>, and <code>next</code>. Operations marked **Write** must include the latest <code>rev</code> and <code>request</code>, with <code>request</code> set to the previous response's <code>next</code>. After a timeout, resending the identical request safely retrieves the already committed result. If the revision is stale, refresh state before continuing.

<pre><code class="language-powershell">'{"action":"panel"}' | python -B $cli</code></pre>

<details>
<summary><strong>Expand the complete CLI action list</strong></summary>

### User database

| Action | Type | Function |
| --- | --- | --- |
| <code>init</code> | Initialize | Create a local SQLite user database on first use. Creates an empty database; does not import practice materials. |
| <code>doctor</code> | Read | Check database format and integrity, and list included material packs. |
| <code>backup</code> | Local maintenance | Create a consistent backup and return its filename. |
| <code>restore</code> | Local maintenance | Inspect a backup first; archive the current database and restore only with <code>confirm: true</code>. |

### Material management

| Action | Type | Function |
| --- | --- | --- |
| <code>seed</code> | Write | Import by pack name returned by doctor. Use missing_only=true to fill only missing topics in an existing scope. |
| <code>ingest</code> | Write | Save or incrementally update stacks, topics, sources, and per-topic verification results. |
| <code>catalog</code> | Read | View material coverage and verification status for a stack/version or an individual topic. |
| <code>material</code> | Read | Read original criteria and previous material by material snapshot identifier. |
| <code>confirm</code> | Write | Bind user confirmation of supplementary materials to the current material snapshot. |
| <code>reorganize</code> | Write | Merge duplicate topics, or split assessment scope while preserving historical identity records. |

### Sessions and answers

| Action | Type | Function |
| --- | --- | --- |
| <code>panel</code> | Read | Display profile, recommendations, all options, role history, unfinished sessions, and post-session tasks. |
| <code>sessions</code> | Read | List historical sessions by time, status, technology stack, and question count. |
| <code>start</code> | Write | Confirm configuration and create a session. |
| <code>resume</code> | Read | Restore the original question, follow-up, pending-scoring state, or completed session. |
| <code>candidate</code> | Read | Select topics by mode, role, profile, and deduplication criteria, returning available sourced question wordings. |
| <code>ask</code> | Write | Lock the main question, source, and scoring basis; return question and source. |
| <code>answer</code> | Write | Save the original main or follow-up answer; may explicitly record skipping the main question. |
| <code>follow</code> | Write | Save at most one short follow-up for the current question, checking a single point. |
| <code>evidence</code> | Read | Retrieve original answers, question snapshot, and scoring material after an answer exists. |
| <code>grade</code> | Write | Save per-point scores and update replayable profile evidence. |
| <code>end</code> | Write | End the session, immediately stop asking questions, and enter recap. |
| <code>recap</code> | Read | Retrieve main questions, follow-ups, original answers, judgments, profile, and tasks in original order. |

### Profile and review

| Action | Type | Function |
| --- | --- | --- |
| <code>profile</code> | Read | View profile, tested coverage, strengths, weaknesses, and unresolved mistakes, or drill down to individual topics and original links. |
| <code>pending</code> | Read | List question attempts awaiting review. |
| <code>dispute</code> | Write | Isolate disputed scoring so it does not affect the profile. |
| <code>review</code> | Write | Append review conclusions or exclusion rationale and revoke active rules dependent on disputed samples. |
| <code>repeat</code> | Write | Save a post-explanation restatement separately; does not overwrite the original or count as independent evidence of mastery. |
| <code>calibrate</code> | Write | Publish auditable evidence mappings and profile parameters based on real answers and scoring rationale. |
| <code>audit</code> | Read | View current rule version, changed samples, before/after parameters, or revocation history. |

### Post-session maintenance

| Action | Type | Function |
| --- | --- | --- |
| <code>plan</code> | Read | List sources to recheck, related topics, and calibration samples from the session. |
| <code>maintain</code> | Write | Save offline tasks or submit version verification results and mark impacted topics. |

</details>

<details>
<summary><strong>How do I safely migrate to a custom directory?</strong></summary>

Migration uses SQLite online backup; it does not copy a database in active use directly. Fully exit other Codex/Work windows first, then set `$cli` as above in PowerShell 7 and run in that terminal:

```powershell
# Temporarily clear the current terminal variable so the backup comes from the old default database
Remove-Item Env:BAGU_DRILL_DATA_DIR -ErrorAction SilentlyContinue
'{"action":"backup"}' | python -B $cli
```

Record the backup filename in response `data.name`. Once the command succeeds, the backup is closed and can be copied to the new directory:

```powershell
$oldDir = Join-Path $env:LOCALAPPDATA 'bagu-drill'
$newDir = 'D:\BaguDrillData'
New-Item -ItemType Directory -Path $newDir -Force | Out-Null
if (Test-Path -LiteralPath (Join-Path $newDir 'drill.sqlite3')) { throw '目标目录已存在练习库；停止迁移并先核实目标库，不能继续恢复。' }
Copy-Item -LiteralPath (Join-Path $oldDir '把这里替换成 data.name') -Destination $newDir
```

The placeholder `把这里替换成 data.name` means “replace this with data.name.” Configure the Windows user environment variable for the target directory, then fully exit and restart Codex/Work:

```powershell
[Environment]::SetEnvironmentVariable('BAGU_DRILL_DATA_DIR', $newDir, 'User')
```

After restarting, set `$cli` in a new terminal and first perform a preflight check on the backup in its new location. Replace the example filename with the actual `data.name`:

```powershell
'{"action":"restore","name":"实际备份名.bak"}' | python -B $cli
```

The target directory must not contain `drill.sqlite3`. If it does, stop migration rather than confirming restoration or overwriting it. Check the returned `schema` and `revision`. Only confirm restoration if preflight succeeds and matches the old backup:

```powershell
'{"action":"restore","name":"实际备份名.bak","confirm":true}' | python -B $cli
'{"action":"doctor"}' | python -B $cli
'{"action":"sessions"}' | python -B $cli
'{"action":"panel"}' | python -B $cli
```

Restoration returns the target database archive name. `doctor` verifies the schema and SQLite integrity; check that the revision, session count, and panel contents match the old database. If access is denied, an incompatible target database exists, migration is interrupted, or verification fails, stop and preserve the old database, backup, and target directory as they are. Do not run `init`, overwrite the target database, or remove files. Keep both the old database and backup until the new one is verified and let the user decide on cleanup. The environment variable only configures a path; it cannot bypass Codex/Work sandbox permissions.

</details>

## Update guide

The installer copies a Skill into the Codex directory. **Updating only the source does not update the installed version.** Practice records live separately in a local user directory; Skill updates do not require rebuilding the database.

1. **Back up practice records.** If the database exists, run `backup` above and obtain the filename. Suspend use of the Skill.
2. **Get the latest source.** Run `git pull --ff-only` in the original repository. For ZIP installations, download again and extract to a new directory.
3. **Preserve the previous version.** Find the `bagu-drill` directory printed at installation, check local modifications, and move only that directory outside `skills` as a backup. Do not move the entire `skills` directory or user database.
4. **Reinstall.** Run `python -B install.py` in the new source directory. Start a new Codex session and have it check historical sessions to confirm existing progress remains readable.

For an older Redis database, you can say “Preserve existing AOF and history; back up, then add only missing Redis 7.0 topics.” First resume or end any active session. The agent uses `seed` with `missing_only=true`, skipping local names and retired IDs. Review the changes and reconfirm. If the original AOF topic was experienced-hire only, filling gaps will not arbitrarily make it available for campus hiring. Updating a topic with the same name requires separately comparing `catalog` snapshots before incremental addition.

## FAQ

<details>
<summary><strong>Why can't I find $bagu-drill after installation?</strong></summary>

Start a new session, then check the script path using `Test-Path` in [common commands](#common-commands). Confirm the installation terminal and Codex use the same Windows user and `CODEX_HOME`, and that the installation directory includes `SKILL.md`.

</details>

<details>
<summary><strong>Why is a topic still marked pending verification after a perfect score?</strong></summary>

The 0–5 score evaluates this particular answer. Mastery also depends on repeated independent answers and rules calibrated with real samples. When evidence is insufficient, it remains pending verification. Correct guesses and repetition immediately after an explanation do not count directly as mastery. Disputed questions are excluded from the profile until review.

</details>

<details>
<summary><strong>Where are practice records stored? Will changing workspace lose them?</strong></summary>

Workspaces on the same computer and Windows user share a practice database. With `BAGU_DRILL_DATA_DIR` configured, use `drill.sqlite3` in that directory; otherwise use `%LOCALAPPDATA%\bagu-drill\drill.sqlite3`. If history suddenly disappears, check the user, directory, and access permissions first rather than initializing a new database.

If resume returns access denied (e.g. error code 13), the current session cannot access the data directory; it does not establish corruption. Authorize the user database directory through the current Codex session's permission settings and reread the existing database. Do not run `init`, switch to an empty database, or automatically restore a backup. If the database is busy, wait for other practice windows to finish and retry.

The database and backups contain original answers and do not use additional application-level encryption. Do not upload them or store them in public repositories. Codex reads content required for grading and review. The Skill requires online searches to use only public technical keywords and generalized role information.

</details>

<details>
<summary><strong>How do I restore from a backup?</strong></summary>

Set `$cli` as described in [common commands](#common-commands) and replace the example filename with the backup's returned `data.name`. The following command performs preflight only.

```powershell
'{"action":"restore","name":"实际备份名.bak"}' | python -B $cli
```

Check `schema`, `revision`, and `latest`. **Restoration returns the current database to the backup's state; newer records will not appear in the restored database.** If you accept that, close other processes accessing it and rerun the same JSON object with `"confirm":true` added. The original database archive directory is returned in `archive`. Finally, verify with `doctor` and `sessions`.

</details>

<details>
<summary><strong>How do I run local tests?</strong></summary>

Run at the source root. Tests isolate user data in temporary directories; Ruff is only for development checks.

```powershell
python -B -m unittest discover -s tests -v
ruff check --no-cache install.py scripts tests
ruff format --check --no-cache install.py scripts tests
```

</details>

---

[Skill workflow](SKILL.md) · [Invocation protocol](references/protocol.md) · [Architecture and data design](doc/ARCHITECTURE.md) · [Product requirements](doc/PRD.md)

## License

Original software and documentation are licensed under the [MIT License](LICENSE). See [NOTICE.md](NOTICE.md) for license boundaries of third-party materials, dependencies, and marks.
