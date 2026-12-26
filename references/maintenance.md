# 场后检查、复核与校准

## 每场执行

复查面经时一并核对已登记的 interview 题意、原帖位置和轮次。仅署名变化时更新对应关联，保留原技术判据和进度。题目出处失去依据时将 interview.checked 设为 false。若连岗位关联也无法确认，按实际情况撤下该关联的核验状态。历史题次的来源保留出题时记录。

结束后 plan 带 sid 查看全部关键链接、关联点及独立样本。实际打开官方发布记录与 links 中的原文，对照 catalog 的技术主张和适用条件。检查每个相关点，区分排版变化、版本差异和原依据错误。新技术版本用独立范围接入，不用新版改判旧答。当前范围发生实质变化只更新受影响点，提供 reason。暂缺依据时设置 conflict，不能继续出题。网络中断用 maintain* 带 sid 和 blocked 原因，后续 panel.pending 逐场恢复。

通用 MQ 没有统一产品版本。release 选本场用到的官方模式或规范链接，observed 写“通用”并在 difference 逐项说明实现条件。不得虚构发布号。

每场对比原答、理由与后续独立表现。先排除错判与版本问题，再检查映射、题权、重复折减和两侧阈值是否持续失真。证据不足维持原值，写明样本缺口。检查完用 maintain* 带 sid、release（官方版本记录 URL）、observed（实际观察版本）、difference、calibration（检查结果及依据）、checks。checks 以每个原 URL 作键，值含 finding（定位及结论）和 affected（需更新的关联 id 列表，无变化为空）。有变化另带 batch，只含这些点的完整最新资料。报告旧新差异、待复验点、重算影响及下次建议。

## 复核

pending 列出待复核。用 dispute* 带 sid、tid、reason 隔离已判结果，回到 evidence 的原答和原版本核对。review* 同样带上述标识和理由，再带修订的 grade 或明确 exclude=true。未解决保持隔离。repeat* 带 sid、tid、text 追加讲解后复述。审计用 audit 带 stack、version 看规则列表，或带 rule 标识看细节。

## 证据充分才调整

不为凑齐参数生成样本。对照 plan.samples 和 evidence 核实真实作答、相同口径、反复不一致及新条件下的跨场表现。逐项论证取值和反例，复查支持才提交。至少引用一组原题与相似重复作答，并与后续跨场独立变式对照。仅具备结构化字段不代表统计依据充分。用户不必自行给数。

calibrate* 带 stack、version、pid、previous（前规则 ID，首次 null）、samples（真实题次 ID 数组）、verified_real=true、reason、comparison、review 和 values、basis。后两者均包含以下五键，basis 各写对应推导、证据引用和调整理由。values 中 map 按已验证整数分字符串映射到 category、pos、neg 三字段，未支持的分数留空缺。weight 是该能力同难度题族的题权，discount 是重复贡献的几何折减系数，master 与 weak 分别为正负阈值，未校准方向用 null。缺少题权或折减依据时不发布。按当前技术口径回放历史，核对返回的 before、after。有争议时撤出相关样本及依赖它的生效规则，复核后重新评估。
