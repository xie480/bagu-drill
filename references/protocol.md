# 调用协议

先确定 SKILL.md 的绝对目录。PowerShell 7 单次读取示例，路径替换为实际位置。

```powershell
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
@'
{"action":"panel","select":{"stack":"MySQL","scene":"校招","role":"后端","job":"Java 后端","rank":"应届","version":"8.4"}}
'@ | python -B "<Skill绝对目录>/scripts/drill.py"
```

每次只传一个对象。不要把原答作为脚本命令行参数，不把原答拼接为可执行代码。含特殊字符时用 JSON 转义，保留原文。返回对象有 data、rev 和 next。以下标 * 的写操作必须另外带最新整数 rev 及 request，直接用上次的 next。超时重送原请求，内容变了换标识。报错或修订变化先 panel、resume 回读，不能声称保存成功。内部请求不得混入无关配置。

## 开场

- init 显式创建空库。doctor 看格式和公开包。panel 可给 number（历史编号）和 select（配置子集）。finishing 非空时优先用该 sid 恢复补判。job_count 是岗位、场景符合的数量，coverage 的分母是全栈该版本可练点。有 pending 时接续场后检查。
- 配置为 stack、version（精确字符串）、scene、role（来源岗位族，例如后端）、job（具体岗位）、rank（职级）、mode、reply。由明确的岗位推导岗位族，无法确定再询问。模式名称用 panel 的原值。
- catalog 带 stack、version，可加 filter 对象含 scene、role，或 pid 查看核验详情。资料操作见 material.md。start* 使用 panel 同样的 number、select，带 confirmed=true，返回 sid。
- profile 带 stack、version，可加 pid 下钻。单点返回字段 history 和 open 分别列出历史与未解决错题的 tid，不是操作名。latest 是最近证据，links 中的 sid、tid 可传给 evidence。sessions 查看场次索引，material 带 snapshot 回查原始资料及 previous。跨窗口用 panel.active.sid 或已知 sid 恢复。

## 场内

每项带 sid。题次操作另带 tid。只按步骤显示业务内容，内部引用不发给用户。

| 操作 | 其余输入和结果 |
|---|---|
| resume | 返回阶段、原题或可补显反馈。待答 slot 为 0 或 1 |
| candidate | 用户明确复测才传 retest 为目标 pid。已覆盖后继续且有实质变式才传 variants=true |
| ask* | 带 candidate 原请求的可选参数、pid 取 candidate 值、snapshot、question。有前题给 difference，只有新条件下独立推理才给 independent=true，单纯换皮不算。返回 tid |
| answer* | tid、slot（主答 0，追答 1）、text 原答。明确跳过主问用 skip=true 代替 text |
| evidence | tid，已答后取 answers、material、grades。原答不改写 |
| follow* | tid、index 为单个 rubric 下标（从零计）、text 为单点短追问（最多 100 字符） |
| grade* | tid、grade 对象。明确不答追问时加 skip_follow=true，单评主答。不可可靠判定时 grade 仅传 pending=true 和 reason |
| end* | 可带 tid、slot、text 一并存末答。已结束仍可 grade 补判 |
| recap | 含原题、原答、历次判分、资料和画像，最后判定生效 |

grade 结构示意。每个 part 按 rubric 原顺序列全 marks，命中须带本次原话子串，不得复制示意文字。部分得分说明缺失条件。category 仅为语义建议，正式映射交给已校准规则。

```json
{"score":3,"category":"部分掌握","reason":"指出读取范围，缺少生效时机","parts":[{"score":3,"kind":"独立","reason":"仅解释了范围","marks":[{"hit":true,"quote":"本次事务","reason":"识别了范围"},{"hit":false,"reason":"未交代何时建立"}]}]}
```

kind 为独立、猜测或复述，category 为正确、部分掌握或错误。汇总按全部原答覆盖去重，后续澄清可修正先前说法，不能简单相加。
