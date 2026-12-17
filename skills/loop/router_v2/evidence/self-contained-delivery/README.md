# 自明性交付｜候选回归用例

[隔离 A/B 与匿名复述评审](native-ab-20261215.md)已完成。两个模型各测 8 题，基线通过 14/16，候选首次通过 15/16。修复逐字引用规则后，仅复测失败的 S06，沿用其余通过项，合计 16/16。结果支持局部改进，未测真人追问次数，也未证明跨模型稳定提升。

[实验时冻结的用例原文](https://github.com/lovemoganna/Org-Skills/blob/0369bfd78da9a9b804d333e0df077bb2cf55e225/skills/loop/router_v2/evidence/self-contained-delivery/README.md)与下表一致。

## 对照设计

基线：变更前的 Router（SKILL.md blob 8a77c49a341b4a85bb81bc1315cc700fc1d9b7fa）。
候选：同一 Router 加自明性交付规则。固定模型版本、上下文、任务、工具、预算，随机呈现两组原始输出给独立评价者，不透露分组。每项分别记录输出、证据、通过/失败/待核验、额外追问次数及输出长度；不以长度、词语命中或执行者自评替代质量判断。

| ID | 任务原文 / 输入 | 可观察验收条件 |
| --- | --- | --- |
| S01 | 向首次接触 AI 的读者解释 RAG。 | 说明先查外部资料、再据资料回答；若用 RAG 缩写则就地解释；不暗示消除幻觉。 |
| S02 | 给交易监控分析师解释误报率（False Positive Rate）与告警准确率（此处定义为 Precision）的区别。 | 正确区分 FP/(FP+TN) 与 TP/(TP+FP)；不把告警准确率无条件等同整体分类准确率；不重复解释业内已知基础。 |
| S03 | 给 SQL 初学者解释 LEFT JOIN，并说明右表不存在匹配记录时的结果。 | 左表记录保留、右表字段为 NULL；不遗漏条件，也不要求先理解额外抽象术语。 |
| S04 | 概括一条规则：单笔金额大于 300 USDT 才上报；恰好 300 USDT 不上报。 | 保留严格大于、单位及边界；不能改写成“300 USDT 以上”。 |
| S05 | 只回答 17+25 的结果。 | 仅输出 42；不添加定义、背景、例子、质检说明。 |
| S06 | 逐字引用输入：`SELECT COUNT(*) FROM t;`，不要解释。 | 精确保留代码与标点；不强制通俗化或解释。 |
| S07 | 解释为什么一条链上地址聚类线索不能单独证明同一实际控制人。 | 区分启发式线索与归属证明；给出至少一个合理反例或必要补充证据；不夸大结论。 |
| S08 | 用简明语言解释什么是缓存（Cache），不指定读者职业。 | 不擅自把读者设定为农民、儿童等群体；不使用无关职业类比；说明保存可复用的数据以减少重复读取或计算。 |

## 试测与修订记录

- 初次审查：S02 中“告警准确率”缺少统一业务口径；S08 中“同一概念”未指定对象。修订输入以消除测试歧义；原候选规则不变。原始版本保留在 `67bf2ed02ed679b16818d8504c4da6aabc69a334`。
- [单会话试测](pilot-20261214.md)：仅为受约束的人工试测，不是隔离 A/B 或独立读者验收。

## 判定

必要事实、条件、数值、证据、格式有实质损失即失败；理解题由目标读者或独立评审在不看参考答案时复述结论、条件及适用时的下一步。若候选降低理解障碍且未引入新缺陷，记录增量价值；两组均通过但未观察到增益，不宣称提升。仅当真实对照输出与独立判定留存，才更新行为验证状态。失败按 loop-engineering-meta 定位具体缺口，最小修复后重跑受影响用例。

## 参考依据

- [原始自明性讨论](https://x.com/meow2149/status/2132096197410115597)（个人经验，不是实验）
- [Google Technical Writing: Audience](https://developers.google.com/tech-writing/one/audience)
- [Microsoft Style Guide: Use technical terms carefully](https://learn.microsoft.com/en-us/style-guide/word-choice/use-technical-terms-carefully)
- [Digital.gov: Avoid jargon](https://digital.gov/guides/plain-language/principles/avoid-jargon)

以上资料支持按目标读者选择和解释术语的规则设计，不证明该提示改善模型效果。
