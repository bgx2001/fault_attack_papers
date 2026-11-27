# Proposition 2 与本地公开约束的独立静态证据审计

**日期：** 2026-11-27  
**范围：** 仅阅读正式论文、FIPS 204、源码及既有静态记录；未修改代码，未重跑合成验收，未启动 LP、BKZ、G6K 或枚举实验，未读取私钥真值。  
**对象：** *Uncompressing Dilithium’s Public Key* 的 Proposition 2、其本地不等式实现，以及这些证据能够支持的结论边界。

## 结论摘要

1. **论文 Proposition 2 在其前提下为 `PROVEN`。** 本地 `bound_from_hint` 的两个非零 hint 公式、negacyclic 卷积符号映射以及 `lowbits_centered` 的边界处理，分别与论文和 FIPS 204 对应；本轮回读未发现这些公式的转写错误。
2. **公式对应不等于本地全部缓存已经证明有效。** 对每一条缓存约束，其有效性仍为 `CONDITIONAL`：必须假定原签名合法且属于同一公钥、`c/z/h` 解码正确、公开矩阵与 `LowBits` 重建正确、缓存无遗漏且无错位。
3. **全部 400 万条签名、完整缓存及全局整数存在性 H 仍为 `UNVERIFIED`。** 既有公开审计只覆盖 31 条原始签名、1,890 个抽样 hint 值和旧检查点的 700,000 行；它没有证明全部签名通过验证，也没有独立重建全部缓存。
4. **当前数值证据没有建立整数唯一性或完整恢复。** 当前检查点为 1,250,000 行、`MAX_ITERS_NEEDS_REVIEW`；poly 0 证书为 `NUMERIC_LIMIT_INCOMPLETE`、认证坐标 0、`complete=false`。最后一次猜测移动量约为 `7.08×10⁻⁹`，这只是迭代停滞记录，不是直径、唯一性或正确性证书。
5. **本地流程不是论文完整实验的逐步复刻，相关复刻主张为 `MISMATCH`。** 论文实验同时使用零 hint 与非零 hint，而当前缓存只保留非零 hint；本地签名器、LP 求解器和启发式半径调度也不同。这些差异不推翻 Proposition 2，但禁止直接搬用论文的恢复率、签名数量和运行时间。
6. 此前唯一一轮通用合成验收的结论 **原样保留为 `FAIL_SOUNDNESS`**。其中 H04 说明局部坐标证书不能替代全局整数存在性 H；该反例既不被本轮静态审计追溯改写，也不能被外推为真实缓存已经不可行。

## 一、理论前提

### 1.1 公开量与 Proposition 2

令

\[
r=\operatorname{LowBits}_q(Az-ct_1 2^d,2\gamma_2),\qquad x=-ct_0 .
\]

论文对合法签名给出：

- 若 `h=0`，则 `|x+r| ≤ γ2−β−1`；
- 若 `h=1` 且 `r>0`，则 `x ≥ γ2+β+1−r ≥ 0`；
- 若 `h=1` 且 `r<0`，则 `x ≤ −(γ2+β+1)−r ≤ 0`。

这里的关键前提是：`σ=(c̃,z,h)` 为签名算法产生的合法签名，并且使用同一密钥对应的公开 `A,t1`。证明还使用签名拒绝条件 `|LowBits(Az−ct)| < γ2−β` 以及 `||ct0||∞ < γ2`，不是对任意伪造字节串都成立。[paper_uncompressing_dilithium_crypto2025](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/paper_uncompressing_dilithium_crypto2025.txt "citation")，PDF 第 11–12 页，Proposition 2 及其证明

FIPS 204 的 `Sign_internal` 在第 21、23、26、28 行给出了相应的低位拒绝条件、hint 生成和 `||ct0||∞` 检查；`Verify_internal` 第 9 行定义公开可计算的 `Az−ct1·2^d`。[fips204](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/fips204.pdf "citation")，Algorithm 7（标准页 25）与 Algorithm 8（标准页 27）

### 1.2 LowBits 的精确定义

FIPS 204 规定 `mod±α` 的代表元范围为 `−ceil(α/2) < m′ ≤ floor(α/2)`。`Decompose` 先计算该中心剩余，再在 `r+−r0=q−1` 时执行 `r1=0, r0=r0−1`；`LowBits` 返回这个 `r0`。[fips204](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/fips204.pdf "citation")，第 2.3 节及 Algorithms 36–38（标准页 40–41）

本地实现先计算 `rp=w mod q` 和 `r0=rp mod 2γ2`，在 `r0>γ2` 时减去 `2γ2`，再于 `rp−r0=q−1` 时执行 `r0−=1`。对 ML-DSA-44 的偶数 `2γ2`，这与上述定义逐步相同，包括边界特判。[t0_common](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/t0_common.py "citation")，第 146–152 行

### 1.3 全局存在性 H

本报告将 H 定义为：

> 在声明的 `t0` 整数边界内，至少存在一个完整的整数向量，同时满足所选全部公开约束；若这些约束声称来自真实签名，则真实 `t0` 应属于该可行集。

若全部签名合法、公开字段重建正确且缓存完整保真，Proposition 2 可推出 H。反之，只得到某个实数 LP 猜测、若干坐标极值或局部整数证书，并不能独立推出 H。H 不是“已经证伪”，而是**当前缺少覆盖完整输入链的独立证明**。

### 1.4 可证明算法与启发式算法

论文 Algorithm 5 在其假设下具有终止与恢复论证，但每次直径计算需要 `2×256` 个 LP；实际实验采用启发式 Algorithm 6。Remark 13 明确指出，不恰当的 `(Ci,δi)` 可能使真值离开假定球，导致结果偏离甚至 LP 不可行，因此不能把 Algorithm 5 的保证自动转移给任意 Algorithm 6 参数序列。[paper_uncompressing_dilithium_crypto2025](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/paper_uncompressing_dilithium_crypto2025.txt "citation")，PDF 第 21–22 页，Algorithms 5–6、Proposition 4、Remarks 12–13

## 二、现有证据与等级矩阵

等级含义：

- **`PROVEN`**：正式定理、标准定义或本报告可直接核对的代数恒等推导，且前提明确。
- **`CONDITIONAL`**：结论在列明前提下成立，但本地前提尚未全部独立验证。
- **`UNVERIFIED`**：当前缺少足够的独立证据；不表示已经否定。
- **`MISMATCH`**：理论、实验描述与本地实现范围存在明确不一致；不自动表示底层数学错误。

| 编号 | 被审计命题 | 等级 | 静态证据与边界 |
|---|---|---|---|
| T1 | Proposition 2 的三类不等式 | **PROVEN** | 正式论文给出命题与证明；适用对象是满足签名算法条件的签名。 |
| T2 | `bound_from_hint` 忠实表达两个非零 hint 公式 | **PROVEN** | `r>0` 返回下界 `γ2+β+1−r`，`r<0` 返回上界 `−(γ2+β+1)−r`，与 Proposition 2 一致。[t0_common](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/t0_common.py "citation")，第 178–184 行 |
| T3 | 稀疏卷积行的符号与下标 | **PROVEN** | 在 `Rq=Zq[X]/(X²⁵⁶+1)` 中，`m=(i−p) mod 256`；`p≤i` 时 `(-ct0)i` 的系数为 `−cp`，`p>i` 折返产生额外负号，故为 `+cp`。源码与之相同。[t0_common](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/t0_common.py "citation")，第 168–175 行 |
| T4 | `lowbits_centered` 与 FIPS 204 的 LowBits 定义一致 | **PROVEN** | 中心代表元及 `q−1` 边界均逐步对应 Algorithms 36–38；该判定是函数公式对应，不是全链路 KAT 认证。 |
| T5 | `compute_w_batch` 所表达的公开公式 | **PROVEN** | `w′=Az−ct1·2^d` 与 FIPS 204 `Verify_internal` 第 9 行一致。[t0_common](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/t0_common.py "citation")，第 155–164 行 |
| I1 | 当前外部依赖、NTT/INTT、解码器及矩阵展开的具体实现与标准完全等价 | **UNVERIFIED** | 源码结构未见明显公式矛盾，但常数、`SampleInBall` 和 `ExpandA` 委托给外部 `dilithium_py`；本轮未冻结其版本，也未找到覆盖当前数据的独立 KAT/交叉验证输出。 |
| C1 | 一条正确解码且来自合法签名的缓存约束包含真实 `t0` | **CONDITIONAL** | 由 T1–T5 可推出；前提是该签名的合法性、同公钥关系及该行的完整重建均已成立。 |
| D1 | 全部 400 万条签名均为同一公钥下的合法签名 | **UNVERIFIED** | 公开审计没有调用签名验证，也没有核对消息；其 31 条原始样本只用于缓存字段重建。[audit_t0_blind_public_1106](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/t0_blind_1106/audit_t0_blind_public_1106.py "citation")，第 48–92 行 |
| D2 | 全部缓存字段无遗漏、无错位且可独立复现 | **UNVERIFIED** | 既有记录仅覆盖 31 条样本、1,890 个 hint 值，缓存不匹配数为 0；这支持抽样一致性，不支持全量完整性。[public_audit](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/t0_blind_1106/public_audit.json "citation")，第 7–44 行 |
| H1 | 当前完整约束系统的全局整数存在性 H | **UNVERIFIED** | D1、D2 与 I1 尚未闭合；局部实数猜测和局部坐标结果不能替代 H。 |
| M1 | 当前缓存复刻论文完整实验的全部不等式输入 | **MISMATCH** | 当前只遍历 hint 指示位置并过滤 `LowBits=0`；论文实验表格明确分别统计零 hint 与非零 hint。[t0_attack](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/t0_attack.py "citation")，第 45–57 行；[paper_uncompressing_dilithium_crypto2025](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/paper_uncompressing_dilithium_crypto2025.txt "citation")，PDF 第 23–25 页 |
| M2 | 本地签名器是 FIPS 204 `Sign_internal` 的逐步复刻，且其文档所述验证已经嵌入执行 | **MISMATCH** | 本地 `y` 由 `numpy.random` 直接采样，而非标准第 11 行的 `ExpandMask`；`main` 未执行文档字符串所称的逐批 `dilithium_py.verify` 与 MakeHint 全检。该差异不证明输出签名无效，但不能据此宣称标准逐步复刻或已有内嵌验证证据。[t0_signer_local](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/t0_signer_local.py "citation")，第 1–5、50–126 行 |
| N1 | 当前 poly 0 已建立全坐标整数唯一性 | **UNVERIFIED** | 证书状态为 `NUMERIC_LIMIT_INCOMPLETE`，认证坐标为 0，`complete=false`。[poly0_cert](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/t0_poly0_cert_1127/poly0_cert.json "citation")，第 12–18 行 |
| R1 | 当前严格盲完整 `t0` 已恢复 | **UNVERIFIED** | 当前 `completed_polys=[]`，没有全多项式恢复证书；既有运行时间汇总也只是元数据，不是恢复证据。[state](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/t0_blind_1127/state.json "citation")，第 10–18、246–250 行；[reference_runtime_summary](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/t0_blind_1106/reference_runtime_summary.json "citation") |

## 三、既有本地检查究竟支持什么

### 3.1 公开缓存与检查点审计

`public_audit.json` 的 `all_checks_pass=true` 只表示该脚本列出的检查在其执行快照中未失败：文件长度与哈希、31 条样本的缓存字段一致性、旧检查点行号与边界，以及当时 700,000 行对保存猜测的数值满足性。记录的最大约束违反约为 `1.33×10⁻⁸`，低于脚本阈值 `10⁻⁵`。[public_audit](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/t0_blind_1106/public_audit.json "citation")，第 43–55 行；[audit_t0_blind_public_1106](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/t0_blind_1106/audit_t0_blind_public_1106.py "citation")，第 94–150 行

该结果**不能外推**为：全部 400 万条签名合法、全部缓存无遗漏、当前 1,250,000 行已复核、真实 `t0` 属于当前 LP，或整数解唯一。公开审计快照是 `next_iter=14`，当前检查点已是 `next_iter=25`，两者不能混用。

### 3.2 真值辅助检查

`t0_validate.py` 读取私钥和旧 `t0_sigs_50k.bin`，用真实 `t0` 做 NTT、MakeHint 与不等式满足性检查；`t0_check_sigs.py` 同样读取真实 `t0`，签名验证只覆盖首尾及随机抽样。即使这些脚本成功运行，它们也属于真值辅助回归或抽样证据，不能替代严格盲 H 的公开证明；本轮还未找到对应运行日志，因此不把它们记为当前已复现结果。[t0_validate](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/t0_validate.py "citation")，第 27–35、75–93 行；[t0_check_sigs](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/t0_check_sigs.py "citation")，第 11–24 行

签名生成阶段读取私钥与攻击求解阶段禁止读取私钥是两个不同边界。当前盲检查点和 poly 0 证书均声明 `private_key_read=false`、`existing_t0_candidate_used=false`；这些字段是流程证据，不是约束数学有效性的证明。[state](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/t0_blind_1127/state.json "citation")，第 1–9 行；[poly0_cert](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/t0_poly0_cert_1127/poly0_cert.json "citation")，第 4–7 行

### 3.3 当前数值记录

当前 poly 0 已从 50,000 行迭代至 1,250,000 行，`C` 降至 1，最后一次移动量为 `7.083372111083008×10⁻⁹`；状态明确为 `MAX_ITERS_NEEDS_REVIEW`，且 `sample_diameter_deferred=true`。这些记录支持“最后一次猜测变化很小”，不支持“全坐标区间宽度小于 1”。[state](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/t0_blind_1127/state.json "citation")，第 237–250 行

证书程序要求 256 个坐标的 512 个极值 LP 全部最优返回、区间宽度满足阈值，并最终检查整数赋值；其自身也限定证书域为“所选 LP 行及 HiGHS 数值最优性”，而非精确有理数证明。实际输出在首个未完成情形下停止，故当前没有任何已认证坐标。[certify_t0_blind_poly_1126](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/certify_t0_blind_poly_1126.py "citation")，第 135–192 行；[poly0_cert](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/t0_poly0_cert_1127/poly0_cert.json "citation")，第 12–20 行

## 四、适用性限制

1. **合法签名前提不可省略。** Proposition 2 不是任意 `(c̃,z,h)` 字节串的普适不等式；签名来源、消息与公钥对应关系属于数学适用条件，而非单纯工程元数据。
2. **只使用非零 hint 是信息子集。** 过滤 `LowBits=0` 不会由该过滤本身制造错误不等式，但会改变约束集合、收敛表现和论文实验可比性；论文表格中的两类不等式数量不能直接与本地非零 hint 行数比较。
3. **启发式筛选没有自动继承 Algorithm 5 的保证。** 本地在 `move<5` 时把 `C` 缩小为原来的四分之一，并依赖迭代上限与延迟抽样直径；这不是论文方法 1 的固定逐轮减半序列。论文 Remark 14 允许其他启发式序列，但其结果需要独立证据。[t0_blind_resume_1106](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/t0_blind_1106/t0_blind_resume_1106.py "citation")，第 141–190 行
4. **数值稳定、整数唯一与恢复正确是三个不同命题。** 猜测移动量小只描述相邻迭代；极值区间证明当前实数 LP 的坐标宽度；整数唯一性还需要正确的全局可行域与严格认证；恢复正确则要求该唯一整数确为签名密钥对应的 `t0`。
5. **论文性能不能直接外推。** 论文使用参考实现和 `lp_solve`，机器为 i7-10850H 2.70 GHz；Dilithium-2 两种方法分别报告 474,026 和 179,354 条签名及相应运行时间。当前自定义签名器、HiGHS、非零 hint 子集和调度均不同，因此这些原始数字只能作为论文实验记录，不能当成本地预计耗时或成功率。[paper_uncompressing_dilithium_crypto2025](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/paper_uncompressing_dilithium_crypto2025.txt "citation")，PDF 第 22–24 页，Experimental Results、Tables 5–7
6. **通用合成反例的边界必须保持。** H04 的完整整数解集为空，却在坐标 1 产生 `CERTIFIED_UNIQUE_INTEGER(0)`；唯一一轮 12 例验收因此为 `FAIL_SOUNDNESS`。它证明“局部坐标认证不能省略全局 H”，不证明真实缓存为空，也不授权追溯修改历史结果。[acceptance_report](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/synthetic_outer_acceptance_1127/acceptance_report.md "citation")，第 5–16、27–30、54–58 行

## 五、尚未验证事项

| 未验证事项 | 当前缺少的独立证据 | 等级 |
|---|---|---|
| 外部依赖与所有编解码、NTT/INTT、矩阵展开的完全标准等价 | 冻结版本、标准向量及当前实现的可复核输出 | **UNVERIFIED** |
| 全部 400 万条签名与消息、同一公钥的对应及合法性 | 覆盖全量数据或可验证采样推断的独立验证记录 | **UNVERIFIED** |
| 全部缓存行的无遗漏、无错位重建 | 独立实现的完整重建、计数与逐字段一致性证据 | **UNVERIFIED** |
| 当前 1,250,000 行保存猜测的公开数值复核 | 对当前快照而非旧 700,000 行快照的独立结果 | **UNVERIFIED** |
| 全局整数存在性 H | 闭合上述输入链，或等价的公开数学证书 | **UNVERIFIED** |
| 当前 LP 的整数唯一性 | 覆盖全部坐标的可靠极值/整数认证；当前认证坐标为 0 | **UNVERIFIED** |
| 完整严格盲 `t0`、后续 `s1` 与端到端攻击 | 独立端到端成功证据；本轮没有新增此类证据 | **UNVERIFIED** |

## 六、最终结论

本轮没有发现 `bound_from_hint`、negacyclic 卷积符号或 `LowBits` 边界处理与正式理论相矛盾；这些**公式级**结论可记为 `PROVEN`。但本地每条缓存约束只有在合法签名和正确重建等前提下才包含真实 `t0`，故其应用是 `CONDITIONAL`。

目前不能把论文定理成立升级为“全部本地缓存已经独立证明有效”。全部签名与缓存、全局整数存在性 H、当前整数唯一性及完整严格盲恢复仍为 `UNVERIFIED`；论文完整实验复刻和本地标准签名器逐步复刻的主张为 `MISMATCH`。当前 1,250,000 行及极小迭代移动量只是数值观察，`NUMERIC_LIMIT_INCOMPLETE` 不能被表述为算法未命中、数学不可行或恢复成功。

**本阶段最终判定：理论依据已厘清，本地公开约束的完整有效性尚未独立证明；数值收敛不等于整数唯一，整数唯一也不自动等于真实恢复。此前 `FAIL_SOUNDNESS` 原样保留，本轮静态审计到此结束。**

## 审计来源固定信息

- 正式论文：Azevedo-Oliveira 等，*Uncompressing Dilithium’s Public Key*，CRYPTO 2025，LNCS 16000，pp. 417–443，DOI `10.1007/978-3-032-01855-7_14`；本地 PDF SHA-256：`ec6fee5500e9933884092aacccdd782ed30afd25e36f63dcd1fe712fc4f799aa`。[paper_uncompressing_dilithium_crypto2025](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/paper_uncompressing_dilithium_crypto2025.pdf "citation")
- 标准：NIST FIPS 204，*Module-Lattice-Based Digital Signature Standard*，2024-08-13；本地 PDF 为 65 页、3,291,746 字节，SHA-256：`57239b9f84c03227eda3ca0991204dc7764c79af9ce2e6824eda774918d46b6b`。[fips204](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/fips204.pdf "citation")
