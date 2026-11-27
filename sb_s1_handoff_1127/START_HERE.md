# ML-DSA-44 完整 \(s_1\) 严格盲恢复：新窗口交接

日期：2026-11-27  
用途：在同一工作区的新窗口继续 **SB（严格盲）完整 \(s_1\) 恢复** 研究。  
当前主线：**SB817 系数包已经公开审计；盲 \(t_0\) 的来源与数值证书仍未闭合。**

## 1. 一句话状态

**TA887 已两次恢复完整原始 \(s_1\)，但 SB 尚未构造合格完整实例、尚未运行 SB \(s_1\) 求解、尚未恢复 SB 完整 \(s_1\)。** 本交接包只把 TA887 当作构造和验收的正对照，不把它的输入或结果注入 SB 路线。

## 2. 包内数据地图

| 包内路径 | 内容 | 使用边界 |
|---|---|---|
| `data/public/ml_dsa_pk.bin` | 当前 ML-DSA-44 公钥 | 允许；SHA-256 固定为 `991cfd3efb3bf4dd611ecaefb28d6c84f7094c080c922b79b56bf1dd0f51d002` |
| `data/public/s1flips_current_1126.csv` | SB 校正使用的 `(off,mask,shift)` 等声明可观测元数据 | 允许，但可观测性是威胁模型假设 |
| `data/sb_input_1126/candidate_package.json` | 817 完全确定系数及全部 1024 坐标候选信息 | 当前 SB 系数主输入 |
| `data/sb_input_1126/base.json` | 基础公开校正结果 | 公开重放与审计 |
| `data/sb_input_1126/expanded.jsonl` | MISS 扩展候选 | 只覆盖声明扩展空间，不代表排除未覆盖空间 |
| `data/sb_input_1126/consensus.json` | 跨批共识收缩结果 | 与候选包及公共审计配套 |
| `data/sb_input_1126/input_manifest.json` | SB 输入、代码和命令哈希 | 注意其中引用的原始绝对路径 |
| `data/sb_input_1126/signature_manifest.jsonl` | 2216 份故障签名的文件名和哈希 | 实际签名在包外原目录 |
| `data/sb_input_1126/public_audit.json` | 独立公钥审计 13/13 | 只证明系数包和公开校正，不是完整恢复 |
| `data/sb_input_1126/recovery_readiness.json` | SB 准备状态 | 其中旧 70 万行 \(t_0\) 快照已由 1127 的 125 万行状态取代 |
| `data/t0_blind_1127/state.json` | 最新公开 LP 状态 | poly 0、125 万行、next_iter=25、MAX_ITERS_NEEDS_REVIEW |
| `data/t0_blind_1127/state.npz` | 公开 LP 数值检查点 | 不是已认证 \(t_0\) |
| `data/t0_blind_1127/input_manifest.json` | 1127 有界续跑来源与配置 | 保留运行历史，不代表建议继续同型加行 |
| `data/t0_poly0_cert_1127/poly0_cert.json` | poly 0 证书结果 | `NUMERIC_LIMIT_INCOMPLETE`、认证坐标 0 |
| `data/t0_poly0_cert_1127/poly0_cert.npz` | 未完成证书的公开数值状态 | 不能当成恢复输出 |
| `data/t0_blind_1106/public_audit.json` | 早期公开审计 | 覆盖范围有限，不能证明全部缓存或全局 H |
| `code/` | SB 校正、审计和公开 \(t_0\) 脚本 | 先审查再运行；旧 `t0_attack.py` 具有真值能力，禁止默认用于 SB |
| `docs/` | 理论、证据链、验收规范和失败报告 | 先读路线与失败边界 |

`PACKAGE_MANIFEST.json` 记录每个包内文件的实际大小和 SHA-256，并登记包外公开输入。该清单是交付核验依据，不是数学正确性证书。

## 3. 包外但必须可访问的公开输入

### 3.1 公开 LP 缓存

原路径：

`C:\Users\DELL\Documents\kimi\tasks\2026-09-08\16-40-18-b5d7c65d\h3c-12700\t0_blind_1106\cache_full_public.npz`

大小：1,109,403,960 字节。  
SHA-256：`97e3c3dac293b09953e676138f02a4d6baa48ffd37a2f8cf05766899ea69bde4`。

该文件是继续审查／计算盲 \(t_0\) 所必需的公开缓存。为免重复占用约 1.11 GB，本轻量 ZIP 没有复制它；在同一工作区直接使用原路径。如果跨机器迁移，必须另外携带并核对哈希。

### 3.2 SB 故障签名目录

原路径：

`C:\Users\DELL\Documents\kimi\tasks\2026-09-08\16-40-18-b5d7c65d\h3c-12700\faulty_sigs_s1`

包含 2216 份、每份 2420 字节的签名，文件名和逐文件哈希见 `data/sb_input_1126/signature_manifest.jsonl`。本 ZIP 不重复收录这些签名；只有重新执行基础校正或独立审计时才需要访问它们，使用冻结候选包本身不需要重放签名。

## 4. 最新数量与状态

### SB817 系数包

- 完全确定：817；未完全确定：207。
- 至少一个已知比特：1015/1024；已知比特总数：2690。
- 1／2／3／4／5 候选坐标数：817／155／29／14／9。
- 全坐标直接候选积：\(2^{249.86126537489977}\)。
- 公共审计：13/13；最终决策：`SB_COEFFICIENT_PACKAGE_VALIDATED_T0_BLOCKED`。
- `sb_lattice_constructed=false`、`sb_s1_solver_run=false`、`sb_s1_recovered=false`。

### 最新盲 \(t_0\)

- 当前多项式：0；没有已完成多项式。
- `next_iter=25`，`rows_in_lp=1,250,000`。
- 状态：`MAX_ITERS_NEEDS_REVIEW`。
- 最后一次移动量约 `7.083372111083008e-09`，只是数值观察。
- poly 0 全坐标证书：`NUMERIC_LIMIT_INCOMPLETE`，认证坐标 0，`complete=false`。
- 没有生成合格的 `recovered_poly_0.npy`，更没有完整 \(4\times256\) 严格盲 \(t_0\)。

## 5. TA／SB 隔离规则

### 允许进入 SB 求解侧

- 公钥、公开消息与签名公开字段。
- 本包 SB817 候选及其公开来源证据。
- 公开 LP 缓存与公开数值状态。
- 明确声明为攻击者可观测的故障元数据。

### 禁止进入 SB 求解、配置、候选排序或停止逻辑

- `ml_dsa_sk.bin`、故障私钥、`s1key_*.bin`。
- `t0_recovered.npy` 及其他历史 TA \(t_0\)。
- `mb_full_*.json` 及其他 TA 系数产品。
- TA887／824 的实例、基、检查点、恢复候选和真值审计结果。
- 真实完整 \(s_1,s_2,t_0\)、目标向量、真值距离、真值命中和真值早停。

特别注意：`build_real887_f1_1126.py` 硬编码读取 `mb_full_1126.json` 和 `t0_recovered.npy`，不得用它直接生成 SB 实例。`real887_f1_public_1126.py` 仅可作为公开数学函数参考，复用前仍须审查。

真值只能在独立事后身份审计中使用，不得回传。没有公开域唯一性证明时，公开有效候选不自动等于原始秘密；恢复 \(s_1,s_2,t_0\) 也不等于恢复原始私钥文件中的签名种子 \(K\)。

## 6. 当前数学缺口的准确表述

旧路线试图对完整 \(t_0\) 逐多项式取得全坐标数值证书，目前卡在 poly 0 的 LP 极值计算未完成。它既没有证明整数唯一，也没有证明数学不可恢复。

替代静态评审指出：沿用当前 \(m=48\) 构造时，只有所选 48 个方程行对应的 \(t_0\) 坐标直接进入格；最终候选也可研究只依靠公钥、完整 \(s_1\) 和逐坐标合法 \(s_2\) 存在性的 `Power2Round` 验证。因此，完整 1024 项 \(t_0\) 不是该特定构造的必要输入。

但“48 坐标＋松弛外包唯一整数证书”仍有三个不可省略的前提：

1. 每条公开约束对真实 \(t_0\) 有效，索引、符号和边界均可独立审计。
2. 全局整数存在性 H 成立；局部坐标区间不能在没有 H 时签发真实值证书。
3. 浮点极值必须转化为独立可验证的保守界，并正确向外取整。

唯一一轮 12 例通用合成验收已经以 `FAIL_SOUNDNESS` 结束：H04 全局无整数解，却在坐标 1 错发 `CERTIFIED_UNIQUE_INTEGER(0)`。该失败必须保留，现有实现不得被称为已认证外包后端。

## 7. 新窗口的工作顺序

1. 只读核对 `PACKAGE_MANIFEST.json`、包内文件和包外公开输入；不要先运行攻击脚本。
2. 阅读 `docs/t0_route_static_review_1127.md`、`docs/t0_outer_certificate_math_acceptance_prereg_1127.md` 和 `docs/synthetic_outer_acceptance_report.md`。
3. 区分“完整 \(t_0\) 旧路线的数值阻塞”和“按需坐标新路线的条件性数学依据”，不要把两者合并成一个成功率判断。
4. 在任何真实公开数据计算前，冻结来源、目标坐标映射、数学域、保守数值证书、预算、三态状态和停止条件，并取得用户确认。
5. 只有合格的 SB \(t_0\) 输入闭合后，才建立新的 SB 格实例和 manifest；不得复用 TA 实例或把 \(\beta=40\) 当作已证明足够的 SB 参数。
6. 成功只由独立完整公开验证确认；有界未命中不得写成数学不可恢复。

可直接复制 `PROMPT.txt` 到新窗口。新窗口第一次回复应只做核验和数学缺口汇报，不自动启动真实计算。
