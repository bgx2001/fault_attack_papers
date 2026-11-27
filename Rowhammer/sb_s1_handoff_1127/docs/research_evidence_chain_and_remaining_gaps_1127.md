# 研究证据链总审计与阶段性结论整理

日期：2026-11-27  
研究对象：自有 H3C 平台上的 DDR Rowhammer 故障泄露、ML-DSA-44 部分系数恢复、\(t_0\) 理论与完整 \(s_1\) 恢复研究  
审计性质：**只读静态证据审计，不是重新执行实验或独立重算全部数学证明**

---

## 0. 结论先行

### 0.1 当前最重要的事实

**本研究已经在 TA（真值辅助输入、无真值求解）强泄露模型下，两次独立恢复了冻结 887 档对应的完整原始 \(s_1\)，并完成公开验证、资源测量和隔离事后真值身份审计；但 SB（严格盲）端到端恢复仍未实现。** 两次运行分别耗时 44.22 秒和 45.93 秒，峰值 RSS 分别为 144.20 MiB 和 145.07 MiB；两轮公开验证均为 33/33，两轮事后身份审计均为 10/10，恢复候选的 \(s_1\) 与 \(s_2\) 均各有 1024/1024 个系数与原始值一致。[real887_E1_E3_end_to_end_evidence_1126](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real887_E1_E3_end_to_end_evidence_1126.md "citation"), [real887_f3_flatter_b40_1126.truth_audit](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real887_f3_flatter_b40_1126.truth_audit.json "citation"), [real887_f5_flatter_b40_repro1_1126.truth_audit.corrected](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real887_f5_flatter_b40_repro1_1126.truth_audit.corrected.json "citation")

严格盲线的最新有效成果是 **817 个完全确定系数的公开来源系数包**，不是完整 \(s_1\) 恢复。该快照包含 1015/1024 个有部分信息的坐标、2690 个已知比特，尚有 207 个未完全确定坐标；公开审计 13/13 通过，但记录同时明确 `complete_strict_blind_instance_ready=false`，阻塞项为 `blind_t0_not_yet_certified`。[public_audit](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/sb_input_1126/public_audit.json "citation"), [recovery_readiness](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/sb_input_1126/recovery_readiness.json "citation")

因此，本报告统一采用以下总判定：

| 研究终点 | 当前判定 | 允许的含义 |
|---|---|---|
| 真实硬件故障泄露与签名校正链 | **已有真实实验事实** | 已在自有平台上形成翻转、密植、故障签名、校正和部分系数泄露证据 |
| TA887：E0 构造有效 | **达成** | 真实目标属于声明候选域和原始格 |
| TA887：E1 完整候选与原始身份 | **达成** | 公开有效完整 \(s_1\) 候选已产生，事后审计确认原始 \(s_1\) 身份 |
| TA887：E2 声明预算内可行 | **达成，但仅限冻结实例与配置** | 两次均有外部墙钟和峰值内存证据 |
| TA887：E3 独立复跑 | **达成，但不构成成功率估计** | 第二次从冻结原始基重新开始，使用新公开种子 |
| SB817：严格盲系数包 | **达成中间输入成果** | 系数来源和公开校正审计闭合到该快照 |
| SB：完整 \(s_1\) 与端到端攻击 | **未达成** | 严格盲 \(t_0\)、SB 格构造、SB 求解和完整恢复均未闭合 |
| ML-DSA 数学安全性或 NIST 安全等级 | **未被本研究重新证明或重新量化** | 结果是条件化实现安全攻击，不是普遍破解 ML-DSA |

### 0.2 三个必须原样保留的失败状态

1. **`FAIL_SOUNDNESS`**：通用合成整数证书验收中，H04 的完整整数解集为空，却在坐标 1 产生了错误的 `CERTIFIED_UNIQUE_INTEGER(0)`。该反例证明局部坐标证书不能替代全局整数存在性，历史失败不得追溯改写。[acceptance_report](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/synthetic_outer_acceptance_1127/acceptance_report.md "citation")
2. **`STRUCTURAL_GATE_FAILURE`**：824 档 Flatter 后出现 11 个嵌入类行，未满足定制枚举后端“唯一 Kannan 行且位于末行”的输入契约；G6K 初始化和 \(\beta=20\) tour 实际没有运行。它不是“目标不在格中”“824 不足”或“资源不可行”的证明。[real824_f2_flatter_b20_1126.report](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real824_f2_flatter_b20_1126.report.md "citation"), [real824_f2_structural_gate_static_review_1126](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real824_f2_structural_gate_static_review_1126.md "citation")
3. **`NUMERIC_LIMIT_INCOMPLETE`**：当前盲 \(t_0\) poly 0 证书认证坐标为 0、`complete=false`；约 \(7.083\times10^{-9}\) 的最后移动量和 1,250,000 行 LP 状态不构成整数唯一性或完整 \(t_0\) 恢复证明。[poly0_cert](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/t0_poly0_cert_1127/poly0_cert.json "citation"), [state](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/t0_blind_1127/state.json "citation")

### 0.3 研究定位建议

论文和汇报应把 **“TA887 的两次低资源完整恢复”作为最强正向实验结果**，把真实平台泄露链、SB817 公开系数包、精确构造审计和数值反例作为支撑成果；不得以这些材料宣称严格盲端到端成功、普遍破解 ML-DSA、恢复原始私钥文件全部字段，或重新测定 NIST 安全等级。当前最重要的证据鸿沟不是“再增加多少软件测试”，而是 **TA 成功所依赖的正确泄露系数与正确 \(t_0\) 尚未全部由严格盲公开来源链取得**。

---

## 1. 审计范围、口径与证据等级

### 1.1 本轮做了什么、没有做什么

本轮只阅读既有论文、FIPS 标准、数学证明、实验报告、运行 JSON 和审计记录，并核对其结论边界。本轮没有连接实验机，没有启动 LP、Flatter、BKZ、G6K、枚举或签名采集，没有修改代码、输入、检查点或历史结果，也没有打开原始私钥或真实秘密数组。文中出现的真值匹配数量均来自**历史隔离事后审计记录**，不是本轮重新读取私钥所得。

本审计核对的是“既有证据能够支持什么结论”。除明确写明精确整数代回、公开验签或独立复核的既有记录外，不把静态阅读表述成重新执行独立验收，也不把不同日期的快照拼接成一次连续实验。

### 1.2 TA 与 SB 必须分开

| 口径 | 固定系数、候选与 \(t_0\) 的来源 | 求解阶段 | 真值允许出现的位置 | 可支持的结论 |
|---|---|---|---|---|
| **TA** | 允许使用既有真值辅助产生的正确泄露和旧 \(t_0\)，运行前冻结 | 不得读取真值、用真值排序、纠错、调参或早停 | 仅独立事后身份审计 | 强泄露模型下的完整恢复 |
| **SB** | 固定值、候选和 \(t_0\) 均须由公开允许集独立生成并审计 | 同样禁止任何真值参与 | 仅独立事后审计 | 严格盲端到端恢复 |

“求解器没有读取真值”只证明求解段无真值，不会自动把上游 TA 输入变成 SB；反之，事后用真值确认一个原本严格盲的产物，也不会抹掉其严格盲来源。824 档预注册规范正式定义了这一边界以及 E0–E3 四级终点。[real824_full_s1_recovery_feasibility_protocol_1125](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real824_full_s1_recovery_feasibility_protocol_1125.md "citation"), 第 2 节

### 1.3 五类证据与一个附加状态

| 标签 | 本报告中的含义 | 不能替代什么 |
|---|---|---|
| **数学定理** | 标准、论文定理或精确整数检查在其明确前提和对象上成立 | 不自动证明本地实现满足前提，也不证明计算可行 |
| **条件性结论** | 在明确泄露模型、候选覆盖、输入来源或有限数学域内成立 | 不得删去条件后推广为普遍结论 |
| **实验事实** | 有冻结输入、日志、公开验证、资源记录或可复核计数 | 单次运行不等于全域证明或成功率 |
| **启发式假设** | GSA、GH/GSO 判据、成本指数、速率拟合和未证明调度 | 不得写成恢复成功、时间保证或剩余安全强度 |
| **未验证事项** | 缺少独立来源、全局存在性、唯一性、端到端或泛化证据 | 不得因长期未证伪而视为成立 |
| **失效／撤回／冻结** | 已发现错误、共同遗漏、档案矛盾或明确停止采用 | 保留历史，不用新结果抹去旧失败 |

---

## 2. 从比特翻转到完整 \(s_1\) 的总证据链

### 2.1 链条总览

| 环节 | 已有证据 | 证据等级 | 当前仍未证明的事项 |
|---|---|---|---|
| DDR 弱单元与 Rowhammer 翻转 | 自有 H3C、Samsung DDR4-3200 平台上取得真实翻转及后续密钥相关故障 | 实验事实 | 对其他设备、DRAM、配置和防护组合的普遍可复现性 |
| 密钥密植、轮转与持久化 | 首个真实 \(s_1\) 比特、字节轮转增益、跨重启同一战役密钥积累等记录 | 实验事实；部分产能解释为启发式 | 任意地址可控放置、任意目标进程或普遍部署条件 |
| 故障签名校正 | TA 校正与只依赖公钥的盲校正均有记录；最新 SB 公共审计重新验证全部基础命中和扩展候选 | 实验事实；数学有效性受故障模型约束 | `(off, mask, shift)` 等元数据在真实攻击中是否总是可观测 |
| 部分 \(s_1\) 系数包 | 早期真实恢复 52、57 个完全确定系数；SB 快照发展到 605、817；TA887 使用 887 个正确固定值 | 实验事实，但日期和来源模式不同 | 把 TA 与 SB 数量混成同一单调产线，或把部分系数当作完整恢复 |
| \(t_0\) 理论约束 | Proposition 2、negacyclic 映射和 `LowBits` 边界公式有理论审计 | 数学定理＋条件性结论 | 全部缓存有效性、全局整数存在性 H、整数唯一性和实际盲恢复 |
| 候选域与格构造 E0 | 887 档 F1 独立审计 28/28、第三路径 18/18；824 档也曾通过对应 E0 审计 | 对冻结实例的精确数学事实 | 目标在格中并不等于约化能找到，亦不证明公开域唯一 |
| 格约化与候选提取 | 887 档单轮 \(\beta=40\) 两次产生公开有效完整候选 | 实验事实 | 对其他档位、维数、参数和 SB 输入的可迁移性 |
| 完整公开验证 | 两轮均 33/33，完整方程、范围和证据链通过 | 实验事实＋公开数学谓词 | 公开有效本身不等于公开域唯一 |
| 原始秘密身份 | 两轮隔离事后审计均 10/10，\(s_1/s_2\) 均 1024/1024 一致 | TA 下的事后实验事实 | 不是无真值唯一性证明，也不恢复原始签名种子 \(K\) |
| SB 端到端 | 最新只有 SB817 输入包；`sb_lattice_constructed=false`、`sb_s1_solver_run=false`、`sb_s1_recovered=false` | 未验证事项 | SB 的 E0、E1、E2、E3 全部仍待建立 |

总链条来源：[project_status_2026-09-22](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/project_status_2026-09-22.md "citation"), [real887_E1_E3_end_to_end_evidence_1126](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real887_E1_E3_end_to_end_evidence_1126.md "citation"), [recovery_readiness](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/sb_input_1126/recovery_readiness.json "citation")

### 2.2 这条链已经在哪一端闭合

当前闭合的是：

> **真实平台泄露研究基础 + 给定 887 个正确固定系数和正确旧 \(t_0\) 的 TA 强泄露实例 → 精确构造审计 → 无真值格求解 → 完整公开验证 → 隔离事后原始身份确认 → 独立复跑。**

当前没有闭合的是：

> **全部攻击者可观测输入独立生成 → 严格盲 \(t_0\) → SB 真实格 E0 → SB 求解 → 完整恢复。**

因此，“完整 \(s_1\) 已恢复”和“严格盲完整 \(s_1\) 尚未恢复”并不矛盾；前者必须带 TA887 限定，后者是当前 SB 状态。

---

## 3. 系数泄露与真实平台证据

### 3.1 已建立的实验事实

早期研究已完成从 Rowhammer 翻转到真实 ML-DSA-44 密钥系数泄露的闭环，而不是仅停留在 DRAM 翻转演示。2026-09-21 的汇总记录为 52 个唯一完全恢复系数、5,147,581 条签名、42 批共 672 份故障签名，真机校正记录 21/21；2026-09-23 验收快照增至 57 个完全确定系数，累计校正记录 41/41。[report_2026-09-21_final](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/report_2026-09-21_final.md "citation"), [acceptance_report_2026-09-23](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/acceptance-0923/acceptance_report_2026-09-23.md "citation")

首个真实 \(s_1\) 比特恢复、后续批量系数恢复、字节轮转约 6.9 倍增益和密钥持久化研究，分别支撑了内存放置、故障校正、数据侧轮转提高命中率以及跨重启积累到同一战役密钥的实验叙述。[finding_s1_first_bit](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/finding_s1_first_bit.md "citation"), [finding_ml_dsa_batch1](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/finding_ml_dsa_batch1.md "citation"), [finding_v91_rotation](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/finding_v91_rotation.md "citation"), [project_status_2026-09-22](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/project_status_2026-09-22.md "citation")

这些结果可支持“在特定自有平台和实验布置下，内存故障能够转化为可利用的 ML-DSA 系数泄露”。它们不自动证明任意进程内存均可被定位、任意签名实现均暴露相同布局，或 TRR、ECC 与操作系统隔离在所有设备上都无效。

### 3.2 TA 故障定位与 SB 公开校正的区别

早期 TA 故障系数定位曾使用真实私钥差分来判定哪个秘密系数发生变化。这类结果适合作为**攻击原理和强泄露模型的实验证据**，但不应写成“从一开始就是严格盲攻击”。

后续 SB 路线把成功判据改为公钥验签：对候选校正后的故障签名重新打包并验证，再按跨批次候选交集收缩系数。2026-11-06 的严格盲快照得到 605 个完全确定系数、971 个唯一系数和 2253 个已知比特，独立公钥审计重新通过 1239/1239 个基础命中和 635/635 个扩展候选；当时完整真实 \(s_1\) 求解因盲 \(t_0\) 与真实方程入口未闭合而没有启动。[real_s1_blind_trial_1106](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real_s1_blind_trial_1106.md "citation")

2026-11-26 的最新 SB 公共审计重新计算得到：基础阶段 750 个完全确定系数，扩展与两轮共识后达到 817 个；2216 行记录中 1876 个基础命中全部公开验证，340 个原 MISS 中有 206 行产生共 1340 个候选且全部公开验证，最终无跨批矛盾记录。[public_audit](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/sb_input_1126/public_audit.json "citation")

### 3.3 最新 SB817 的信息边界

| 指标 | SB817 快照 |
|---|---:|
| 完全确定系数 | 817 |
| 未完全确定系数 | 207 |
| 至少具有部分信息的坐标 | 1015 / 1024 |
| 已知比特 | 2690 |
| 1／2／3／4／5 候选坐标数 | 817／155／29／14／9 |
| 全坐标直接候选积 | \(2^{249.86126537489977}\) |
| 完整严格盲实例就绪 | 否 |
| 当前阻塞输入 | 未经认证的盲 \(t_0\) |

直接候选积只是朴素笛卡尔穷举规模，不是格攻击成本、剩余安全位或恢复时间。[recovery_readiness](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/sb_input_1126/recovery_readiness.json "citation")

SB 威胁模型仍把 `(off, mask, shift)` 等故障元数据声明为攻击者可观测。这是一个**条件性现实假设**；在论文中必须解释其来源和可观测边界，不能把它扩张成对所有部署均无限制成立的攻击能力。[recovery_readiness](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/sb_input_1126/recovery_readiness.json "citation")

### 3.4 早期安全位和采集时间预测不属于实测恢复证据

早期文档曾用 GSA、经典／量子 sieve 指数、混合枚举和实测采集速率估计“多少系数达到多少安全位”“多少天可恢复”。例如 \(\beta=136\) 推导明确依赖 GSA、人为 \(\Delta\beta=+8\)、同质方差近似和只在 \(\beta\le85\) 标定的 tour 时间曲线；文档自身也承认同质误差方差假设偏乐观。[推导-β136](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/推导-β136.md "citation"), 第 4–6 节

因此，“52 系数对应量子 120.6 bit”“约 320 系数达到约 80 bit”“402 已够、500 可小集群天至周级”等历史数字只能保留为**当时模型下的启发式估算**，不能与后来 887 档约 45 秒的真实恢复混为一谈，也不能用来宣称 ML-DSA 的实际剩余安全强度已被重新测定。[成本模型修正-2026-10-23](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/成本模型修正-2026-10-23.md "citation"), [可行性调研-加权混合格攻击-2026-10-12](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/可行性调研-加权混合格攻击-2026-10-12.md "citation")

---

## 4. \(t_0\) 理论、本地实现与盲恢复鸿沟

### 4.1 标准关系与论文定理各自证明什么

ML-DSA 密钥生成满足 \(t=As_1+s_2\pmod q\)，并通过 `Power2Round` 分解为 \((t_1,t_0)\)；公钥公开 \(t_1\)，完整 \(t_0\) 并不直接随公钥给出。签名中的 \(z\)、hint 及 `LowBits`／`MakeHint` 关系由 FIPS 204 规定，这些标准关系不是本团队原创定理。[fips204](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/fips204.pdf "citation"), 算法 6、35–40

*Uncompressing Dilithium's Public Key* 的 Proposition 2 给出从合法签名及 hint 信息约束 \(t_0\) 的数学依据；论文 Algorithm 5 在其假设下具有可证明路线，而实际实验采用启发式 Algorithm 6。静态审计将 Proposition 2 本身、本地 `bound_from_hint`、negacyclic 符号映射和 `LowBits` 边界公式判为 `PROVEN`，但单条缓存约束有效性仍依赖输入和映射前提，全部缓存及全局整数存在性 H 不能由定理自动继承。[t0_paper_theory_review_1127](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/t0_paper_theory_review_1127.md "citation"), [t0_proposition2_static_evidence_audit_1127](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/t0_proposition2_static_evidence_audit_1127.md "citation")

论文 Remark 13 还明确提示错误的 \((C_i,\delta_i)\) 会使真实点离开假定区域，从而造成求解偏离或 LP 不可行。这说明“论文定理成立”和“本地缓存全部有效”是两个不同命题。[t0_paper_theory_review_1127](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/t0_paper_theory_review_1127.md "citation")

### 4.2 本地证据的覆盖边界

既有公开审计只覆盖 31 条原始签名、1890 个 hint 值和旧 700,000 行状态，不能证明全部约 400 万条签名、完整缓存或 H；与论文完整实验复刻还存在 `MISMATCH`，因为当前只使用非零 hint 子集，签名器、求解器和启发式调度也不完全相同。[public_audit](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/t0_blind_1106/public_audit.json "citation"), [t0_proposition2_static_evidence_audit_1127](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/t0_proposition2_static_evidence_audit_1127.md "citation")

最新检查点仍位于 poly 0，具有 1,250,000 行、`next_iter=25` 和 `MAX_ITERS_NEEDS_REVIEW`；poly 0 的正式证书为 `NUMERIC_LIMIT_INCOMPLETE`，认证坐标 0，`complete=false`。数值移动量变小只是数值观察，不是整数唯一性、正确性或完整 \(t_0\) 已恢复的证书。[state](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/t0_blind_1127/state.json "citation"), [poly0_cert](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/t0_poly0_cert_1127/poly0_cert.json "citation")

### 4.3 48 坐标外包和联合 \(t_0\) 格的证据地位

“选定 48 个必需坐标，再以松弛外包区间建立唯一整数证书”的路线目前只有条件性数学评审：它可以定义待证明对象和验收条件，但尚不是本地真实计算结果、全局整数存在性证明或已确立的创新定理。[t0_route_static_review_1127](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/t0_route_static_review_1127.md "citation")

当前 48 行格构造只消费所选方程行对应的 \(t_0\) 信息，所以“完整 1024 项 \(t_0\)”不是该特定构造的逻辑必要条件；但被消费坐标仍须具有正确、稳定且符合 SB 来源要求的值。把 \(t_0\) 进一步纳入联合格同样只是未验证替代构造，不能继承 TA887 在固定旧 \(t_0\)、186 维和 \(\beta=40\) 下的成功记录。[t0_route_static_review_1127](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/t0_route_static_review_1127.md "citation"), [real887_E1_E3_end_to_end_evidence_1126](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real887_E1_E3_end_to_end_evidence_1126.md "citation")

### 4.4 安全解释

\(t_0\) 在某些黑盒安全分析中并不被当作需要保护的秘密，但在本研究的侧信道／故障攻击链中，它会显著降低利用部分 \(s_1\) 泄露构造真实方程的难度。因此，“恢复 \(t_0\)”本身不等于“恢复 \(s_1\)”，而“公钥只暴露 \(t_1\)”也不足以作为针对该类实现攻击的防御证明。[paper_uncompressing_dilithium_crypto2025](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/paper_uncompressing_dilithium_crypto2025.pdf "citation"), [real824_full_s1_recovery_feasibility_protocol_1125](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real824_full_s1_recovery_feasibility_protocol_1125.md "citation")

---

## 5. 格构造、搜索正确性与历史失败

### 5.1 旧格目标成员审计撤回了哪些解释

2026-11-04 的精确整数审计发现，10 份保存实际原始基的实例所形成的 13 份原始基记录全部不包含声明目标，另外两份 hint direct 原始基也未通过目标成员检查。旧 593/612 tour、593 原基及派生随机基上的 100M／300M／1B 枚举“未命中”，因此不能再作为正确目标攻击难度证据；“612 弱于 593”的比较结论被撤回。[lattice_target_membership_audit_1104](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/lattice_target_membership_audit_1104.md "citation"), 第 0、2、4 节

两份 smoke 因原始基缺失且保存实例、约化基命中与重建结果之间存在矛盾，被单独隔离为档案链异常，不能混入普通正负控制。这项审计不影响真实硬件翻转和签名校正数据本身，但清楚说明：**运行时间长、节点多或基行变短，都不能替代目标成员证明。**[lattice_target_membership_audit_1104](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/lattice_target_membership_audit_1104.md "citation"), 第 3–4 节

### 5.2 full-radius 数值边界与 `complete=true` 语义

正式 full-radius 曾被发现漏掉两个精确合法的球面边界解，因此当时程序输出的 `complete=true` 不能自动解释为指定数学域已被完整覆盖。隔离 guard1 后来在 8 个冻结 \(\alpha=0\) 合成案例中达到 1000/1000、遗漏 0，但这只是有限合成回归，不是任意输入、真实 276 维实例或全部数值路径的完备证明。[full_radius_numeric_review_1120](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/full_radius_numeric_review_1120.md "citation")

真实 797 档历史运行两轮共枚举 155,932 节点后仍有 4 个任务未闭合，候选支撑叶和公开命中均为 0。该记录应分类为固定预算和当时数值实现下的运行观察，而不是“797 信息不足”“目标不在格中”或“数学不可恢复”。[full_radius_numeric_review_1120](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/full_radius_numeric_review_1120.md "citation")

### 5.3 cap-box：相对一致不等于绝对正确

cap-box 在 13/13 压力案例中相对 full-radius 的解集差集为空，但两端共同漏掉两个精确合法边界解；内部墙钟几何均值比为 1.053967，即约慢 5.4%，95% CI 为 `[1.020651, 1.087256]`。因此它既没有建立绝对正确性，也没有显示工程加速价值，维持冻结和不采用是符合证据的结论。[cap_box_stress_report_1119](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/cap_box_stress_report_1119.md "citation")

### 5.4 证明—代码矩阵增强了什么、没有增强什么

证明—代码追踪审计共列出 50 项义务：40 项在冻结范围内满足、8 项部分满足、1 项未覆盖、1 项真实研究问题未解决；既有合成验收包括 14/14 正常案例、56/56 split/checkpoint 路径、16/16 故障／语义夹具，独立复核 Missing=0、Extra=0。审计仍保留 U01–U11，尤其涉及 checkpoint 域绑定、数值路径、异常恢复、解释器身份、资源和真实恢复问题。[proof_code_trace_matrix_1125](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/proof_code_trace_matrix_1125.md "citation"), [proof_code_open_issues_1125](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/proof_code_open_issues_1125.md "citation")

这些材料是**声明数学域内的搜索正确性与证据工程贡献**，不是实际恢复能力。它们不能替代一个由算法主动找到未知秘密、再通过完整公钥验证的真实端到端结果。

### 5.5 独立合成端到端阳性对照的边界

既有合成阳性对照人为加入 196 个单值提示，只留下 4 个二值坐标、16 个候选；公开命中 1 个，其余 15 个被 \(s_2\) 范围拒绝，V01–V11 通过，5/5 负控制通过，且事后核对原始 \(s_1/s_2/t_0\) 均 1024/1024 一致。该实验证明了验证链能够识别正确候选和拒绝错误候选，但输入被刻意简化，不能代表真实候选空间、真实格难度或真实资源需求。[synthetic_e2e_and_real824_security_assessment_1125](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/synthetic_e2e_and_real824_security_assessment_1125.md "citation")

---

## 6. 824 档：结构门禁失败的正确解释

824 档包含 824 个固定值、200 个未知坐标，采用 48 行、249 维构造，直接候选积为 \(2^{239.99534656034757}\)。F1 的 28/28 和第三路径 18/18 支持 E0，即真实目标在候选域和原始格内；它们不证明格约化一定会命中，也不证明公开域唯一。[real824_f1_mathematical_review_1125](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real824_f1_mathematical_review_1125.md "citation")

F2 的原始基和 Flatter 后直接基行均未产生公开有效候选，随后因 11 个嵌入类行不满足定制后端输入契约而停止，状态为 `STRUCTURAL_GATE_FAILURE`；G6K 初始化和 \(\beta=20\) tour 没有执行。18.26 秒和 207.60 MiB 只覆盖实际执行的前置阶段，不能外推完整路线资源。[real824_f2_flatter_b20_1126.report](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real824_f2_flatter_b20_1126.report.md "citation")

静态复审进一步指出，“唯一 Kannan 行且位于末行”不是格约化的数学不变量，而是特定枚举后端的输入契约。本轮结果因此应归档为**结构前置条件未满足**，而非密码学负结果；它也不能用于否定后来 887 档 TA 成功。[real824_f2_structural_gate_static_review_1126](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real824_f2_structural_gate_static_review_1126.md "citation")

---

## 7. TA887：当前最强端到端实验成果

### 7.1 冻结输入与 E0 构造证据

887 档使用 887 个完全确定系数、137 个未知坐标和旧 \(t_0\)，这些均属于 TA 来源。未知坐标候选分布为：2 候选 115 个、3 候选 14 个、4 候选 4 个、5 候选 4 个，直接候选积为 \(2^{154.47718738964562}\)；实际构造为 48 行、186 维 Kannan 嵌入，嵌入参数 \(D=6\)。[real887_E1_E3_end_to_end_evidence_1126](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real887_E1_E3_end_to_end_evidence_1126.md "citation"), [real887_t0_m48_scaled36_1126.audit](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real887_t0_m48_scaled36_1126.audit.json "citation")

F1 独立审计 28/28、第三路径 18/18：固定值与真值不符 0，真实未知值被候选域排除 0，公钥方程失败 0，且真实目标精确属于原始格。这是 E0 的强证据，但仍不是恢复成功本身。[real887_f1_1126.independent_review](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real887_f1_1126.independent_review.json "citation")

### 7.2 从 \(\beta=20\) 有界未命中到 \(\beta=40\) 成功

| 阶段 | 配置与独立性 | 结果 | 资源与验证 | 正确解释 |
|---|---|---|---|---|
| F2 诊断 | Flatter＋G6K 初始化＋单轮 \(\beta=20\)，公开种子 887201126 | `NOT_RECOVERED_WITHIN_BUDGET`，完整公开候选 0 | 约 25.41 秒 | 只说明该固定诊断未命中，不证明 887 不足 |
| F3 主运行 | Flatter＋G6K 初始化＋单轮 \(\beta=40\)，公开种子 887401126 | 命中基行 0，产生完整公开有效候选 | 44.22 秒；峰值 147656 KiB＝144.20 MiB；公开验证 33/33 | TA 下 E1、E2 达成 |
| F5 独立复跑 | 新公开种子 887401127，从冻结原始基重新开始，不读取 F3 checkpoint／recovery | 命中基行 146，再次产生完整公开有效候选 | 45.93 秒；峰值 148556 KiB＝145.07 MiB；修正后公开验证 33/33 | TA 下 E3 达成，但不估计成功率 |

F2 记录明确 `private_key_read=false`、`true_s1_or_s2_read=false`、`truth_early_stop_used=false`，同时保留 `not_strict_blind=true`，因为上游固定值与旧 \(t_0\) 是 TA。[real887_f2_flatter_b20_1126.result](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real887_f2_flatter_b20_1126.result.json "citation")

F3／F5 配置、命中、资源及复跑身份见冻结结果和综合证据报告。[real887_f3_flatter_b40_1126.result](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real887_f3_flatter_b40_1126.result.json "citation"), [real887_f5_flatter_b40_repro1_1126.result](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real887_f5_flatter_b40_repro1_1126.result.json "citation"), [real887_E1_E3_end_to_end_evidence_1126](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real887_E1_E3_end_to_end_evidence_1126.md "citation")

### 7.3 原始身份确认与恢复边界

两轮历史隔离事后审计均记录：公开验证 33/33 已通过、求解器在无真值情况下报告候选、候选 \(s_1\) 与原始值 1024/1024 一致、候选导出的 \(s_2\) 与原始值 1024/1024 一致、冻结 \(t_0\) 与原始值一致、输入在审计期间未变化，检查计数均为 10/10。[real887_f3_flatter_b40_1126.truth_audit](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real887_f3_flatter_b40_1126.truth_audit.json "citation"), [real887_f5_flatter_b40_repro1_1126.truth_audit.corrected](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real887_f5_flatter_b40_repro1_1126.truth_audit.corrected.json "citation")

所以可写 **“TA887 完整原始 \(s_1\) 已恢复并独立复现”**。但仍须同时保留四项限制：

1. 原始身份来自隔离事后真值审计，不是公开域唯一性证明。
2. 上游 887 个固定值和旧 \(t_0\) 是 TA，不能改标为 SB。
3. 两次成功不构成成功率、普遍恢复时间或其他档位资源需求估计。
4. 没有恢复原始私钥文件中的签名随机种子 \(K\) 等全部字段，不能写成“原始私钥逐字节恢复”。

### 7.4 F5 验证器转写错误必须保留

F5 原验证曾因预期 F1 哈希常量中 `af5a` 被误写为 `af3a`，导致 `f1_manifest_identity_and_hash_chain` 一项失败，即原记录 32/33。事后只修正该哈希常量并重新核验为 33/33，没有修改冻结输入或求解结果，也没有重跑求解。该修正属于证据链解析修正，应保留原验证哈希和失败项，而不是把历史记录改写成“第一次验证就全部通过”。[real887_f5_flatter_b40_repro1_1126.truth_audit.corrected](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real887_f5_flatter_b40_repro1_1126.truth_audit.corrected.json "citation"), `public_verification_posthoc_correction`

---

## 8. 失败、修正与撤回登记册

| 状态／事件 | 原始观察 | 正确结论 | 不得作出的推断 |
|---|---|---|---|
| **`FAIL_SOUNDNESS`** | 唯一一轮 12 例合成验收中，H04 完整整数解集为空，却在坐标 1 签发 `CERTIFIED_UNIQUE_INTEGER(0)`；错误唯一整数证书 1；状态计数为 10 个 `CERTIFIED_UNIQUE_INTEGER`、20 个 `UNIQUENESS_NOT_CERTIFIED`、1 个 `CONTRADICTION` | 局部坐标证书缺少全局整数存在性前提，验收失败 | 不得追溯改成通过；也不能外推为真实缓存或所有 LP 路线不可行 |
| **`STRUCTURAL_GATE_FAILURE`** | 824 档 Flatter 后有 11 个嵌入类行；定制“唯一且末行”门禁失败；G6K 与 \(\beta=20\) 未运行 | 特定后端结构前置条件未满足 | 不等于目标不在格、算法已完整未命中或资源不可行 |
| **`NUMERIC_LIMIT_INCOMPLETE`** | 盲 \(t_0\) poly 0 认证坐标 0、`complete=false` | 当前数值证据不能认证整数唯一或完整恢复 | 数值停滞不等于数学收敛，也不等于已证明不可能 |
| `MAX_ITERS_NEEDS_REVIEW` | 1,250,000 行、`next_iter=25` 检查点仍需审查迭代上限 | 执行状态和数值证书必须分别记录 | 不得把正常进程退出覆盖成完整性认证 |
| full-radius 边界遗漏 | 两个精确合法边界解被遗漏 | 当时 `complete=true` 的数学覆盖语义不成立 | 后续有限 guard1 回归不能追溯证明旧运行完整 |
| cap-box 共同遗漏与减速 | 13/13 相对差集为空但共同遗漏两个精确解；约慢 5.4% | 相对一致且没有工程采用价值，分支冻结 | 不得称为绝对正确或性能优化成功 |
| 旧格目标不属于原基 | 13/13 保存原始基及两份 hint direct 原基未通过精确成员检查 | 旧未命中和旧档位比较失去目标攻击解释 | 不得用旧十亿节点记录估计正确目标恢复成本 |
| 797 有界未闭合 | 两轮 155,932 节点，4 个任务未闭合，支撑叶与公开命中 0 | 固定实现和预算下未形成恢复证据 | 不得称为全域排除或数学不可恢复 |
| TA887 \(\beta=20\) 未命中 | 单轮诊断完整公开候选 0 | 该配置未命中；后续新配置结果另立身份 | 不得用它否认已经发生的 \(\beta=40\) 成功 |
| F5 哈希转写修正 | 原验证 32/33，修正预期哈希常量后 33/33 | 求解结果不变，验证器证据链发生事后修正 | 不得隐去原失败或把修正说成重新求解 |

三个首要失败及合成状态计数来源：[acceptance_report](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/synthetic_outer_acceptance_1127/acceptance_report.md "citation"), [real824_f2_flatter_b20_1126.report](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real824_f2_flatter_b20_1126.report.md "citation"), [poly0_cert](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/t0_poly0_cert_1127/poly0_cert.json "citation")

其余登记项来源：[state](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/t0_blind_1127/state.json "citation"), [full_radius_numeric_review_1120](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/full_radius_numeric_review_1120.md "citation"), [cap_box_stress_report_1119](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/cap_box_stress_report_1119.md "citation"), [lattice_target_membership_audit_1104](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/lattice_target_membership_audit_1104.md "citation"), [real887_f2_flatter_b20_1126.result](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real887_f2_flatter_b20_1126.result.json "citation"), [real887_f5_flatter_b40_repro1_1126.truth_audit.corrected](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real887_f5_flatter_b40_repro1_1126.truth_audit.corrected.json "citation")

---

## 9. 五类证据逐项归类

| 事项 | 分类 | 当前可支持的最强表述 |
|---|---|---|
| FIPS 204 的密钥生成、签名、`Power2Round`、`LowBits` 和 hint 关系 | 数学定理／标准事实 | 可用来定义合法密钥和公开验证谓词；不是本团队原创 |
| 论文 Proposition 2 与 Algorithm 5 | 数学定理，前提受论文假设限制 | 可解释签名为何包含 \(t_0\) 约束；不是本地缓存全有效的证明 |
| 本地 `bound_from_hint`、符号映射和边界公式 | 数学定理级静态核对 | 公式本身未发现错误；每条缓存仍须满足来源和映射前提 |
| 单条缓存有效、完整缓存有效、全局整数存在性 H | 分别为条件性结论、未验证事项、未验证事项 | 不得由局部公式正确推导全局可恢复 |
| 真实平台翻转、密植、轮转、故障签名与部分系数 | 实验事实 | 证明特定平台上的实现攻击链可运行 |
| SB817 公共系数包 | 实验事实＋条件性威胁模型 | 严格盲输入链取得中间成果，但不是完整实例或完整恢复 |
| TA887 的 E0 目标成员 | 对冻结实例的精确数学事实 | 目标属于候选域和原始格 |
| TA887 两轮完整恢复 | 实验事实；结论以 TA 为条件 | 在该冻结强泄露实例、配置和资源下恢复并可独立复跑 |
| 824 结构门禁失败 | 实验事实 | 特定后端未进入后续约化；不是密码学不可恢复 |
| 12 例合成整数证书验收 | 实验事实，含明确反例 | `FAIL_SOUNDNESS` 成立并保留 |
| guard1、split/checkpoint 和证明—代码矩阵 | 有限合成实验事实＋条件性数学覆盖 | 增强指定域和案例的搜索可信度，不证明真实恢复可行 |
| 合成端到端阳性对照 | 实验事实，但实例被人为简化 | 验证链能识别正确解；不代表真实难度 |
| GSA、GH、GSO 斜率、\(\Delta\beta\)、0.292／0.265 指数 | 启发式假设或模型参数 | 可用于规划和解释，不能作为成功、成本上界或安全位证明 |
| Monte Carlo 采集速率与恢复日期预测 | 启发式假设 | 只描述当时拟合，不是当前恢复能力 |
| “48 坐标＋外包区间唯一整数证书” | 条件性数学路线，真实计算未验证 | 不是已建立创新或真实 \(t_0\) 恢复成果 |
| 联合 \(t_0\) 格 | 未验证构造 | 不继承固定 \(t_0\) 的 TA887 成功 |
| 887 档公开域唯一性 | 未验证事项 | 当前原始身份由事后真值审计确认 |
| SB 完整 \(t_0\)、SB 格 E0、SB 完整 \(s_1\) | 未验证事项 | 严格盲端到端仍未达成 |
| 对其他设备、实现和防御组合的泛化 | 未验证事项 | 当前证据只覆盖声明平台与实验条件 |

---

## 10. 哪些已构成独立科研贡献，哪些仍不足以支撑恢复成功主张

### 10.1 可作为本研究独立贡献的材料

这里的“独立贡献”指本研究自身形成并留有证据的工作，不自动等于“国际首创”；相对全部既有文献的首创性仍需单独文献综述证明。

1. **真实平台故障泄露链。** 在 DDR4／TRR 环境中形成密钥密植、数据侧轮转、持久化、故障签名和系数校正的实验组合，为研究内存故障如何转化为格秘密泄露提供了真实平台证据。[project_status_2026-09-22](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/project_status_2026-09-22.md "citation")
2. **TA887 强泄露模型下的完整恢复。** 887 个正确固定系数和正确旧 \(t_0\) 条件下，186 维构造通过两次独立、固定预算、低资源运行恢复完整原始 \(s_1\)。这是目前最直接、最完整的正向求解证据。[real887_E1_E3_end_to_end_evidence_1126](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real887_E1_E3_end_to_end_evidence_1126.md "citation")
3. **SB817 公开来源系数包。** 通过公钥验证、MISS 扩展和跨批共识获得 817 个完全确定系数，是严格盲输入链的中间科研产物，但其终点必须写成 `SB_COEFFICIENT_PACKAGE_VALIDATED_T0_BLOCKED`。[recovery_readiness](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/sb_input_1126/recovery_readiness.json "citation")
4. **E0–E3 与 TA／SB 分层验收方法。** 将构造有效、公开候选、原始身份、预算内可行和独立复跑分开，避免把“目标在格中”“找到短向量”“公开有效”“真值相同”混成一个成功标签。[real824_full_s1_recovery_feasibility_protocol_1125](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real824_full_s1_recovery_feasibility_protocol_1125.md "citation")
5. **证明—代码—独立证据矩阵与三态失败语义。** 把正常完成、资源未闭合、数值无法认证和结构门禁失败分开，并用反例约束 `complete=true` 的解释范围。[proof_code_trace_matrix_1125](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/proof_code_trace_matrix_1125.md "citation")
6. **有研究价值的负结果。** 包括旧格目标成员审计、full-radius 精确边界反例、H04 全局存在性反例、cap-box 共同遗漏与无加速、824 门禁性质纠正。这些结果可防止错误成本估计和虚假完整性主张。[lattice_target_membership_audit_1104](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/lattice_target_membership_audit_1104.md "citation"), [full_radius_numeric_review_1120](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/full_radius_numeric_review_1120.md "citation"), [acceptance_report](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/synthetic_outer_acceptance_1127/acceptance_report.md "citation"), [cap_box_stress_report_1119](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/cap_box_stress_report_1119.md "citation")

### 10.2 尚不足以支持的主张

| 不足材料 | 为什么不能支持更强主张 |
|---|---|
| TA887 两次成功 | 上游输入是 TA，不能证明 SB；两次运行不能估计成功率或普遍成本 |
| SB817 系数包 | 尚缺合格盲 \(t_0\)、SB 格构造和完整求解，不能宣称端到端恢复 |
| Proposition 2 与 FIPS 关系 | 是既有理论和标准，不是本团队原创恢复算法 |
| 48 坐标外包路线和联合 \(t_0\) 格 | 目前只有条件性推导或未验证构造，没有真实端到端成功证据 |
| GSA／Monte Carlo／旧安全位表 | 是启发式预测，且部分前提后来被实验纠正，不能重新量化 NIST 安全等级 |
| 824 `STRUCTURAL_GATE_FAILURE` | 是工程前置条件失败，不能证明 824 信息不足或格路线数学无效 |
| 797 和旧十亿节点未命中 | 旧格目标成员或数值覆盖存在问题，不能作为正确目标恢复成本 |
| 合成阳性对照 | 候选空间被人工缩到 16，只验证流程，不证明真实规模可解 |
| 大量合成测试通过 | 增强指定域的软件可信度，不替代主动找到未知秘密的科学证据 |
| 完整 \(s_1,s_2,t_0\) 身份 | 不包含原始 \(K\)，不能宣称原始私钥文件逐字节恢复 |

---

## 11. 密码实现安全与防御意义

### 11.1 安全结论应落在实现层，而非误写为标准算法被普遍破解

本研究展示的是：当攻击者能够造成内存位翻转、影响或观察秘密放置，并获得故障签名及相关元数据时，ML-DSA 的部分秘密泄露可能与后续格求解组合成完整 \(s_1\) 恢复。它暴露的是**内存安全、故障弹性、签名预言机和中间值保护共同作用下的实现攻击面**，不是对 ML-DSA 数学单向性或 NIST 标准安全参数的普遍否定。

TA887 还说明，一旦强泄露模型已经提供足够多的正确固定系数和正确 \(t_0\)，剩余恢复在该冻结实例上可能远低于早期启发式模型预期；但这不能反向证明这些强输入在现实严格盲场景中总能获得。

### 11.2 防御需要覆盖整条链

| 防线 | 研究给出的安全含义 | 当前证据边界 |
|---|---|---|
| DRAM／Rowhammer 防护与内存隔离 | 降低秘密页被相邻攻击内存影响和弱单元重复命中的机会 | 本研究未逐一测定各类 TRR、ECC、刷新和隔离配置的有效率 |
| 秘密生命周期与布局管理 | 减少打包私钥和展开秘密长期驻留、跨重启持久化及可被密植的暴露窗口 | “擦除打包私钥即可降低多少产能”的早期数字仍是模型估计，不是通用保证 |
| 密钥与中间值完整性 | 不仅保护 \(s_1\)，也要关注 \(s_2\)、\(t_0\) 和签名中间状态的故障影响 | 恢复 \(t_0\) 不等于恢复 \(s_1\)，但它可增强其他泄露的利用条件 |
| 故障检测与输出前验证 | 在签名离开设备前检测异常并拒绝可能泄露秘密的故障输出 | 具体验证、冗余计算和检测策略的覆盖率需要独立实测 |
| 签名接口与故障元数据暴露控制 | 限制攻击者反复获得故障签名及定位信息，增加跨批关联难度 | 速率限制本身不能消除已经发生的单条故障泄露 |
| 随机化签名 | 可提高部分攻击的重复对齐难度，但不能替代内存与故障防护 | 不能仅凭“使用随机化”宣称本攻击链无效 |
| 公钥压缩与 \(t_0\) 处理 | 只公开 \(t_1\) 不构成针对故障／侧信道组合攻击的充分防御 | \(t_0\) 的黑盒非秘密假设不能直接覆盖物理实现攻击 |

这些措施是由攻击链推导出的防御方向，不应被表述为本研究已经逐项验证有效的对策清单。

### 11.3 论文中的风险表述

合适的风险表述是“在声明的物理故障与泄露模型下，ML-DSA 实现需要把内存故障、秘密布局和签名输出作为一个联合安全边界”；不合适的表述是“ML-DSA-44 已被普遍破解”“NIST 安全级别已降至某一实测比特数”或“任何连网设备都可远程复现”。

---

## 12. 可用于论文写作的材料

### 12.1 理论与模型内容

1. **分层威胁模型：**明确区分 TA 强泄露与 SB 严格盲，逐项列出攻击者可观测的公钥、签名、故障元数据和内存能力。
2. **泄露到 module-LWE 实例的映射：**说明固定系数如何消维、部分候选如何构成离散域、\(t_0\) 如何使 \(s_2\) 成为可消元误差，以及为什么候选覆盖和目标成员是独立门禁。
3. **E0–E3 验收框架：**把数学构造、公开有效候选、原始身份、资源和复跑分开，适合其他部分泄露攻击复用。
4. **搜索证书的作用域：**强调局部坐标证书必须以全局整数存在性 H 为前提，`complete=true` 必须绑定明确数学域，split、checkpoint 和异常不能改变三态语义。
5. **既有理论的适用条件：**可审计并应用 Proposition 2、FIPS 关系和 Kannan 嵌入，但必须清楚标注哪些是已有定理，哪些是本研究的实例化、工程实现或条件性扩展。

### 12.2 实验贡献

- 自有 DDR4 平台上的 Rowhammer、密植、轮转、持久化和故障签名校正实验。[project_status_2026-09-22](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/project_status_2026-09-22.md "citation")
- TA 与 SB 两套来源链，以及严格盲校正从 605 到最新 817 个完全确定系数的快照证据。[real_s1_blind_trial_1106](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real_s1_blind_trial_1106.md "citation"), [public_audit](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/sb_input_1126/public_audit.json "citation")
- TA887 的真实公钥、48 行、186 维构造及精确 E0 审计。[real887_f1_1126.independent_review](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real887_f1_1126.independent_review.json "citation")
- 单轮 \(\beta=40\) 的两次独立完整恢复：44.22／45.93 秒、144.20／145.07 MiB、公开 33/33、事后身份 10/10。[real887_E1_E3_end_to_end_evidence_1126](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real887_E1_E3_end_to_end_evidence_1126.md "citation")
- 完整候选的公开验证、负控制、独立复跑、输入哈希和资源记录。[real887_E1_E3_end_to_end_evidence_1126](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real887_E1_E3_end_to_end_evidence_1126.md "citation")

### 12.3 可写入论文的负结果

- 多份旧 Kannan 原始基不包含目标，旧 tour 和大规模枚举不能用于正确目标成本估计。[lattice_target_membership_audit_1104](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/lattice_target_membership_audit_1104.md "citation")
- full-radius 与 cap-box 的共同边界遗漏说明“相对解集一致”不是绝对正确性证明。[full_radius_numeric_review_1120](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/full_radius_numeric_review_1120.md "citation"), [cap_box_stress_report_1119](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/cap_box_stress_report_1119.md "citation")
- cap-box 实测约慢 5.4%，说明节点不增不等于墙钟优化。[cap_box_stress_report_1119](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/cap_box_stress_report_1119.md "citation")
- H04 反例说明局部唯一整数证书可以在全局无解时错误签发。[acceptance_report](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/synthetic_outer_acceptance_1127/acceptance_report.md "citation")
- 824 结构门禁说明后端输入契约不能被误写成格数学不变量。[real824_f2_structural_gate_static_review_1126](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real824_f2_structural_gate_static_review_1126.md "citation")
- 盲 \(t_0\) 的数值停滞与 `NUMERIC_LIMIT_INCOMPLETE` 说明浮点收敛感不能替代整数证书。[poly0_cert](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/t0_poly0_cert_1127/poly0_cert.json "citation")

### 12.4 必须明确写出的局限性

1. TA887 不是 SB 完整攻击；正确固定值和旧 \(t_0\) 的获取成本没有被这次低资源求解覆盖。
2. SB817 仍有 207 个未完全确定坐标，且最新阻塞项是盲 \(t_0\) 未认证。
3. 公开域唯一性未证明；原始 \(s_1\) 身份由隔离事后真值审计确认。
4. 没有恢复原始私钥文件全部字段，尤其不能声称恢复原始 \(K\)。
5. 两次成功不构成统计成功率，也不能外推到其他系数档、设备、矩阵行数、格维数或求解参数。
6. 早期成本、时间和安全位模型含启发式假设，部分旧实验还受错误格构造影响。
7. 合成测试和证明—代码审计只覆盖声明域与案例，不能替代真实规模端到端证据。
8. `FAIL_SOUNDNESS`、`STRUCTURAL_GATE_FAILURE`、`NUMERIC_LIMIT_INCOMPLETE` 及 F5 验证器事后修正均须保留。
9. 威胁模型中的故障元数据可观测性、秘密放置能力和签名接口暴露具有条件性。
10. 防御措施的普遍有效性和对生产系统的实际风险仍需独立评估。

### 12.5 可直接采用的阶段性结论表述

> 在冻结的 TA 强泄露实例中，给定 887 个完全确定的 \(s_1\) 系数和正确旧 \(t_0\)，本研究构造了 48 行、186 维真实公钥格实例，并在无真值求解条件下通过两次独立单轮 \(\beta=40\) 运行恢复了完整原始 \(s_1\)。两次运行均在约 46 秒、约 145 MiB 峰值内存内完成，公开验证和隔离事后身份审计均通过。该结果证明此强泄露实例在声明配置下可实际、可重复恢复，但不构成严格盲端到端攻击、公开域唯一性证明或原始私钥文件逐字节恢复。[real887_E1_E3_end_to_end_evidence_1126](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real887_E1_E3_end_to_end_evidence_1126.md "citation")

> 严格盲路线已独立形成 817 个完全确定系数的公开来源包，所有基础命中和扩展候选均通过公钥审计；然而，严格盲 \(t_0\) 尚未取得认证，SB 格构造和完整 \(s_1\) 求解尚未建立。因此，TA887 的正向恢复结果与 SB 端到端尚未达成必须同时报告。[public_audit](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/sb_input_1126/public_audit.json "citation"), [recovery_readiness](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/sb_input_1126/recovery_readiness.json "citation")

---

## 13. 最终审计结论

本研究的证据链已经产生一个不能被旧失败记录覆盖的正向终点：**TA887 完整原始 \(s_1\) 已两次独立恢复，并具备公开验证、外部资源测量和隔离事后身份审计。** 这是当前最有力的科研实验成果。

与此同时，严格盲证据链仍停在 **SB817 系数包有效、盲 \(t_0\) 未认证** 的位置。不能把 TA 的求解成功当作 SB 的来源闭合，也不能把数值稳定、合成测试通过、目标在格中或有界搜索未命中分别误写成秘密恢复、实际可行或数学不可能。

所有重要失败与修正均应按原状态保留：**`FAIL_SOUNDNESS` 揭示全局存在性缺口，`STRUCTURAL_GATE_FAILURE` 揭示定制后端门禁与数学不变量的区别，`NUMERIC_LIMIT_INCOMPLETE` 揭示数值观察与整数认证的区别。** 这些负结果与 TA887 的正向结果共同构成当前最可靠、最适合论文表达的阶段性证据链。

本报告完成后，本轮静态审计停止；未自动启动任何后续实验。
