# 824 档 F2 结构门禁与验证器缺陷静态复审

日期：2026-11-26  
复审对象：`real824_f2_flatter_b20_1126`  
复审方式：**仅静态阅读源码、规范、已有 JSON 与日志；未修改求解器，未修改既有实验产物，未启动任何新计算实验。**

## 1. 结论先行

1. **本轮门禁确实按冻结代码触发，但触发不等于数学构造失效。** Flatter 后有 11 个嵌入类行，且唯一末行条件不成立，因此 `STRUCTURAL_KANNAN_ROW_FAILURE:flatter` 是冻结布尔条件的正确执行结果。[real824_f2_flatter_b20_1126.result](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real824_f2_flatter_b20_1126.result.json "citation")，`gate_failure` 与 `stage_summaries`
2. **“唯一 Kannan 行且位于末行”不是格约化必须保持的数学不变量。** 它是本项目定制枚举后端的直接输入契约；把该契约用于阻断本次 G6K 初始化，是冻结流程的实现选择，不是已证明的数学必要性。
3. **原有文档没有给出“约化后仍必须唯一且位于末行”的数学证明。** 已找到的是原始基构造性质、历史经验观察和定制枚举器的输入要求，三者不能合并升格为普遍数学定理。
4. **历史 645 档提供了直接反证：** Flatter 后和 G6K 初始化后均出现过“唯一嵌入行但不在末行”，同时目标精确整数回代仍为真，且流程继续完成 β=20。因此“位于末行”至少不是目标格成员关系或 G6K 流程能够执行的必要条件。[real645_t0_m32_coset_1109.geometry](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real645_t0_m32_coset_1109.geometry.json "citation")，`stage_records.flatter` 与 `stage_records.g6k_initialized`
5. **本轮没有漏扫这 11 个直接基行。** 当前扫描器逐行处理了全部 11 行，均在候选支撑检查中被排除；门禁阻断的是后续 G6K，而不是当前基行扫描。[run_real824_f2_flatter_b20_1126](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/run_real824_f2_flatter_b20_1126.py "citation")，第 120–185 行
6. **资源可行性仍为 UNKNOWN。** 18.26 秒和 207.60 MiB 只覆盖原始基扫描、一次 Flatter 和 Flatter 后扫描；G6K 与 β=20 没有运行，不能据此推断完整路线的资源需求。
7. **验证器解析缺陷没有发现向历史代码传播的证据。** 它不影响本轮求解结果和原始日志；本轮验证已通过隔离的事后解析修正完成。但本次没有重新验收所有历史报告，不能作出“全部历史报告均已再证明”的扩大结论。

建议保留并进一步明确状态：

| 项目 | 静态复审后的状态 |
|---|---|
| F1 | `CONSTRUCTION_VALIDATED_ONLY_E0` |
| F2 | `STRUCTURAL_GATE_FAILURE` |
| 当前冻结路线 | `FROZEN_STRUCTURAL_PRECONDITION_NOT_MET` |
| 数学构造是否失效 | `NOT_ESTABLISHED_BY_THIS_OBSERVATION` |
| G6K 初始化 | `NOT_RUN` |
| β=20 tour | `NOT_RUN` |
| 完整路线资源可行性 | `UNKNOWN` |
| 完整 \(s_1\) 恢复 | `NOT_ACHIEVED` |

## 2. 门禁来源追溯

### 2.1 F1 明确证明的是原始构造与原始格成员

824 档 F1 审计证明了固定值、候选覆盖、公开方程、48 个模行整除关系以及真实目标在**原始格**中的精确整数成员关系。原始基只有最后一行具有非零末坐标，且该坐标为 \(D=6\)，这是构造公式直接给出的性质。[real824_t0_m48_scaled36_1125.audit](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real824_t0_m48_scaled36_1125.audit.json "citation")，`checks` 与 `decision`

F1 没有证明：任意约化基都必须只有一行满足 \(|v_{last}|=D\)，也没有证明该行必须始终处于末尾。

### 2.2 历史约化器只把“唯一性”作为停止条件，位置仅被记录

728/797 的历史约化器均记录 `unique_kannan_row_is_last`，但实际停止条件是 `embedding_class_rows != 1`；没有因为嵌入行不在末行而停止。[reduce_real797_m48_scaled36_1116](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/reduce_real797_m48_scaled36_1116.py "citation")，第 68–99 行；[reduce_real728_scaled36_1110](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/reduce_real728_scaled36_1110.py "citation")，第 63–94 行

当前 F2 则使用：

```python
len(embedding) != 1 or embedding != [array.shape[0] - 1]
```

因此，当前 F2 相较历史约化器新增了“必须位于末行”的阻断作用。这不是对旧约化门禁的原样继承。[run_real824_f2_flatter_b20_1126](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/run_real824_f2_flatter_b20_1126.py "citation")，第 157–185 行

### 2.3 定制枚举器确实需要更严格的输入契约

既有公开枚举导出器要求：只有一行属于 Kannan 类，其余行末坐标均为 0；该行必须位于最后，且末坐标为 +D。C++ 后端把最后一行系数固定为 +1，并再次检查这些条件。[run_real645_t0_public_enum_1109](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/run_real645_t0_public_enum_1109.py "citation")，第 31–52 行；[public_s1_leafdiag_scaled_1110](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/public_s1_leafdiag_scaled_1110.cpp "citation")，第 424–434、611–615 行

所以该条件是**这一特定枚举算法划分固定陪集项与搜索项的实现前提**。本轮 Flatter 后基不能被该后端原样直接接收，这一点成立；但它不能反推出 Flatter 后的格失效，也不能反推出 G6K 数学上不能处理该基。

## 3. 数学性质：为什么唯一性和位置不是约化不变量

令原始基为 \(B\)，只有原始最后一行的末坐标非零且等于 \(D\)。对任意整数行系数向量 \(z\)，有：

\[
(zB)_{last}=Dz_{last}.
\]

若约化输出为 \(B'=UB\)，其中 \(U\) 为幺模整数矩阵，则：

\[
B'_{i,last}=D U_{i,last},\qquad
|B'_{i,last}|=D\iff |U_{i,last}|=1.
\]

幺模变换可以在最后一列产生多个绝对值为 1 的元素，也可以通过行交换改变其位置。因此：

- 嵌入类直接基行的**数量**不是格成员关系的不变量；
- 嵌入类直接基行的**位置**不是格成员关系的不变量；
- 目标属于格，是“存在某个整数组合 \(z\)”的性质，不是“目标必须作为唯一末行直接出现”的性质；
- 即使某份约化基没有直接嵌入类行，也不能单凭这一点排除目标；有多个直接嵌入类行同样不能排除目标。

本段是一般数学推导，不是对本轮 Flatter 变换矩阵的新计算审计。本轮没有保存或核验具体 \(U\)，所以也没有据此新增“目标已再次证明位于 Flatter 后格中”的结论。当前只能说：**本轮观察没有推翻 F1 的原始格成员证明。**

### 整除性应与唯一性、位置分开

`nonintegral_secret` 检查对应构造的逐坐标整除关系，属于构造/解码完整性警报；在格保持不变且解码正确的前提下，末坐标归一为 +D 的目标类向量应满足该关系。本轮已完成行中该计数为 0，支持这些直接行的局部一致性，但不是对所有格向量的全域证明。

因此三类信号不得混写：

| 信号 | 证据性质 | 本轮能支持的结论 |
|---|---|---|
| `nonintegral_secret != 0` | 构造、格保持或解码异常警报 | 本轮未出现 |
| 嵌入类行不唯一或不在末行 | 约化后的基表示性质；特定后端契约 | 冻结契约未满足，不是构造失效证明 |
| 候选支撑／1024 方程／小范围失败 | 对某个具体候选的公开谓词判定 | 11 个直接行均在支撑检查排除；未进入完整候选验收 |

## 4. 本轮观察究竟支持什么

### 4.1 支持的事项

- 冻结条件在 Flatter 后确实为假：11 个嵌入类行，且不是唯一末行。
- 扫描器已经逐一处理这 11 行；没有因为门禁而漏掉当前基中的其他直接嵌入行。
- 所有 11 行都在 `outside_recorded_candidate_support` 阶段被排除，没有生成完整公开候选。
- G6K 和 β=20 未执行；没有对应 checkpoint、GSO 或 tour 资源数据。
- 当前定制枚举后端不能原样直接消费这份 Flatter 后基。

### 4.2 不支持的事项

- 不支持“目标不在格中”或“F1 构造错误”；
- 不支持“824 个系数不足”或“完整 \(s_1\) 不可恢复”；
- 不支持“G6K 无法初始化”或“β=20 已失败”；
- 不支持“所有合法候选已被排除”，因为没有枚举格向量组合，也没有完成后续约化；
- 不支持完整路线资源不足或充足。

因此，最准确的路线标签是：**当前冻结实现的前置条件未满足**。若另将该观察写成 `CONSTRUCTION_INVALID`、`ALGORITHM_NEGATIVE_RESULT` 或 `RESOURCE_INFEASIBLE`，都会超出证据范围。

## 5. 验证器解析缺陷及历史影响

### 5.1 缺陷本体

冻结验证器用行首锚定正则读取 GNU `time -v` 的 CPU、墙钟和最大 RSS 字段，但实际输出字段前含制表符，导致首次验证在资源解析阶段退出。该失败发生在求解完成之后，不是求解器异常。[verify_real824_f2_1126](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/verify_real824_f2_1126.py "citation")，第 80–111 行；[real824_f2_flatter_b20_1126.resource](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real824_f2_flatter_b20_1126.resource.log "citation")

隔离的事后副本仅允许字段名前出现空白，随后输出 27/27 通过的验证结果。原始验证器、资源日志、结果和基文件均未改动。[verify_real824_f2_1126_posthoc](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/verify_real824_f2_1126_posthoc.py "citation")，第 80–112 行；[real824_f2_flatter_b20_1126.verification](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real824_f2_flatter_b20_1126.verification.json "citation")，`checks`

### 5.2 对本轮各类证据的影响

| 证据 | 是否受解析缺陷影响 | 原因 |
|---|---|---|
| `.result.json`、`.metrics.jsonl` | 否 | 由求解驱动在验证器运行前写出 |
| `.flatter.log`、基 checkpoint | 否 | 由 Flatter/驱动直接产生 |
| `.resource.log` 原始字节 | 否 | 解析器只读，原文件哈希保持 |
| 首次验证进程 | 是 | 因字段解析失败而未生成验收输出 |
| 最终 `.verification.json` | 已处理 | 由披露的事后副本重新独立计算 |
| F2 科学状态 | 否 | 仍由实际执行阶段和结构门禁决定 |

27/27 的含义仍是：冻结算法/输入身份、已声明阶段、直接基行公开判定与资源记录一致。它不是完整 \(s_1\) 恢复验收，也不是公开域完整排除。

### 5.3 对其他历史报告的影响范围

工作区 Python 源码静态检索显示：

- `parse_resource` 仅出现在本次 F2 冻结验证器及其事后副本；
- 本次带行首锚点的 CPU/RSS 正则仅出现在冻结验证器；
- 历史 cap-aware、cap-box 和 full-radius 相关代码使用的是另一套 `parse_time_v`，其逐行 `split` 后对键和值执行 `strip`，不受本次前导制表符问题影响。[test_public_s1_candidate_prefix_cap_aware_1118](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/test_public_s1_candidate_prefix_cap_aware_1118.py "citation")，第 64–102 行

所以，**未发现该特定缺陷扩散到历史验证代码的证据，也没有理由仅因此撤销历史报告。** 但本次只做了代码来源与解析路径排查，没有逐份重算历史实验；其他独立解析错误、手工转录错误或历史数据问题不在本次排除范围内。

## 6. 文档措辞与证据边界补充

既有 F2 报告中“运行库哈希在运行前后保持一致”的表述应谨慎理解：运行驱动在启动前核验了冻结运行库，独立验证器复核了 F1/F2 文件与代码，但没有在事后重新哈希全部运行库。更严格的表述应是“运行库身份已冻结并在启动时核验”，而不是把 27/27 解释为包含运行库事后完整性证明。[run_real824_f2_flatter_b20_1126](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/run_real824_f2_flatter_b20_1126.py "citation")，第 86–105 行；[real824_f2_flatter_b20_1126.verification](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/real824_f2_flatter_b20_1126.verification.json "citation")，`checks`

本复审不修改既有报告，只在此保留该限定。

## 7. 最终静态判定

本轮门禁的工程执行是明确的，但其数学解释必须收窄：

> **F2 的冻结结构前置条件没有满足，导致后续 G6K/β=20 未被观察；这不是目标域失效、算法未命中或资源不足的证明。**

“唯一末行 Kannan 类”应被记录为**特定定制枚举后端的输入契约**，不应继续以未加限定的“数学不变量”表述。任何未来门禁变更、继续 G6K 或新预算运行，都需要独立的新预注册和明确批准；本复审没有实施或授权这些动作。
