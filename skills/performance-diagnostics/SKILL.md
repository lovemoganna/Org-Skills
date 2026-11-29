---
name: performance-diagnostics
description: 用真实 profiling 与基线对照定位代码、SQL、数据处理或 Agent 性能瓶颈；先测量再优化，不用于没有运行环境的臆测。
---

# performance-diagnostics

## 执行
1. 固定任务、版本、数据规模、硬件、并发、缓存状态和正确性口径。区分启动、CPU、I/O、网络、数据库等待、内存及模型调用时间；选择适合的 profiler/EXPLAIN/计时工具。
2. 执行基线和代表负载，多次测量、说明冷暖状态及波动；按实测耗时/资源占用列出主要瓶颈，不强凑五个。没有 profiling 证据只报告假设。
3. 根据瓶颈选择最小方案，例如查询计划/索引、批处理、数据结构、独立等待并行、缓存或算法调整；缓存不是天然错误，评估一致性、失效和成本。先验证因果假设再改。
4. 获准后执行同条件前后对照，检查结果等价、错误率、p50/p95（样本足够时）、内存和成本。记录实际增益、不确定性及回滚。
## 验收
真实测量命令与原始结果、瓶颈证据、前后条件一致、正确性未退化。无显著收益就保留或回退。
来源：[Performance profiling](https://copybook.page/t/profile-the-5-slowest-spots-instead-of-adding-a-cache)。
