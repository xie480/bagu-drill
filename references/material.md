# 双来源接入

1. 对缺失范围按岗位族、招聘阶段、技术栈与版本搜索中国大陆一手面经、官方手册、规范或固定版本源码。打开原文，核对标题、章节、问题上下文、例外条件与日期。搜索摘要只能当线索。URL 去掉凭据和查询参数，再核对可访问。转载追到原文，独立性不明不增加记录。不能编造公司、频率、访问日期或核验结果。
2. 先 catalog 看已有点。能力相同复用 id，不同机制另建点。同一栈、版本、id 更新时提交该点完整内容，保留仍有效的原关联。用安装包 resources/redis.json 作最小格式示例。资料值以实际原文为准。来源 locator 写可复查标题与章节，at 写实际读取日 YYYY-MM-DD。面经 origin 指一手原文，role 和 scene 限定受众。技术依据逐条对应 rubric，限定版本和 condition。每条 jobs.claim 写该岗位具体考了什么，rubric.claim 是答案要点。来源与关联都要逐一确认 checked，未核验标 false，缺失用空列表，冲突写 conflict。level 用基础、机制、挑战，core 由岗位证据支持。terms 收录等价术语。来源类型为面经、官方、规范或源码。
3. ingest* 带 batch 完整对象，首次可选 seed* 带 name 为 doctor 返回的包名。预核验公共包也需检查目标范围与适用性。资料正文不得带个人信息。核对变化和缺口，向用户列出版本、来源、覆盖、待核验项及仅有记录或多条独立记录的范围。询问还要补充什么。若有补充，重新核验入库再确认。只有明确完成后 confirm* 带 stack、version、最新 token、complete=true。无合格点则继续检索、请用户补资料或改选。
4. 追加变式沿用考查点。历史身份处理用 reorganize* 带 stack、version、source（旧 id）、targets（已接入的目标 id 数组）、reason。一个目标仅合并同判据的相同能力，多目标为拆分，新点须先逐个核验，不复制历史掌握。变更后重新确认。

## 逐题核对面经

接入和更新时，在一手面经中定位到实际问题所在的段落。核对题意、条件、岗位和轮次，确认与当前考点的判据相符，再在对应的 `jobs[]` 项内填写可选的 `interview`。同一篇帖子提到多家公司时要按段落分别记录，禁止将整篇标题中的公司列表套到每道题。

以下示例对应[后端秋招面经](https://www.nowcoder.com/feed/main/detail/8777fb14cf1a408c9a465456da64252d)的腾讯 CSIG 第二轮。

```json
{
  "ref": "i1",
  "claim": "主从复制实现",
  "checked": true,
  "interview": {
    "question": "MySQL 主从复制的基本原理是什么？",
    "locator": "腾讯 CSIG 第二轮，MySQL 主从复制原理",
    "company": "腾讯",
    "department": "CSIG",
    "round": "二面",
    "checked": true
  }
}
```

- question 使用可直接提问的自然语言，允许整理口语和格式，保持考查范围与场景不变。locator 必须能定位题目。company、department、position、round 只填原文明确的信息，缺失省略。URL、招聘场景和岗位族沿用 ref 指向的原帖。
- 同一道题有多篇独立面经时分别建关联，核对题意和前提一致后使用相同问法。一篇帖子有多道题时每道单独关联。只有知识点、转载、搜索摘要或无法核实具体提问时，不填 interview 或将其 checked 标为 false。撤销时保留未核验标记，不能把旧题署给新公司。
- 校验新题时检查是否仍能按原有 rubric 评价。真实面经与 AI 模拟沿用同一套技术依据，题目署名不改变判分。
