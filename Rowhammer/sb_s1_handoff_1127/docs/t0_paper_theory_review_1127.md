# \(t_0\) 泄露与可恢复性：原论文理论审计

**日期：2026-11-27**  
**范围：只阅读与数学复核，不运行新实验，不制定真实密钥恢复方案。**  
**审计文本：CRYPTO 2025 正式出版版，27 页；SHA-256 `ec6fee5500e9933884092aacccdd782ed30afd25e36f63dcd1fe712fc4f799aa`。**ePrint 页面注明“Minor revision: New practical results have been included”，因此实验数字以正式版表格为准。 [Springer](https://link.springer.com/chapter/10.1007/978-3-032-01855-7_14 "citation"), [Cryptology ePrint Archive](https://eprint.iacr.org/2024/1373 "citation")

## 0. 结论先行

1. **论文确实从诚实签名关系证明了 \(t_0\) 泄露不等式，而不是仅凭数值观察猜测。**但把该定理应用到缓存时，仍须证明签名来源、字段解析、LowBits 边界、卷积符号和行映射均与定理一致。
2. **论文严格区分可证明算法与启发式实现。**Algorithm 5 在其假设下给出可证明终止与恢复；实际实验采用 Algorithm 6，其过滤序列是启发式的，论文明确警告错误的半径或步长可能使真值离开假定球，甚至导致 LP 不可行。
3. **当前本地实现并非论文完整实验输入的复刻。**论文正式版实验表格同时统计零 hint 与非零 hint 的不等式；当前缓存只遍历 hint 指示的位置，并进一步只保留 `LowBits != 0` 的行。因此，论文的签名数量和耗时不能直接外推到当前数据路线。 [t0_attack](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/t0_attack.py "citation")，第 45–56 行。
4. **数值收敛、整数唯一和恢复正确仍是不同结论。**启发式候选接近不动点，不证明真值仍在可行域，不证明可行域只有一个整数点，也不证明输出等于原始 \(t_0\)。
5. **\(t_0\) 恢复本身不等于 \(s_1\) 恢复。**论文的安全意义主要是：黑盒安全本就不依赖 \(t_0\) 保密，而实际恢复 \(t_0\) 会使依赖该值的侧信道攻击假设更现实；不能把这一点扩大为端到端秘密钥恢复。 [paper_uncompressing_dilithium_crypto2025](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/paper_uncompressing_dilithium_crypto2025.pdf "citation")，PDF 第 2–4 页。

## 1. 泄露不等式究竟来自哪里

令签名公开字段为 \((\tilde c,z,h)\)，并定义公开可计算量

\[
w=Az-ct_1 2^d,\qquad r=\operatorname{LowBits}_q(w,2\gamma_2).
\]

论文 Proposition 2 对诚实签名 `Sig` 的输出给出：

- 若 \(h_i^{[j]}=0\)，则
  \[
  |(-ct_0)_i^{[j]}+r_i^{[j]}|\le \gamma_2-\beta-1.
  \]
- 若 \(h_i^{[j]}=1\) 且 \(r_i^{[j]}>0\)，则
  \[
  (-ct_0)_i^{[j]}\ge \gamma_2+\beta+1-r_i^{[j]}\ge0.
  \]
- 若 \(h_i^{[j]}=1\) 且 \(r_i^{[j]}<0\)，则
  \[
  (-ct_0)_i^{[j]}\le-(\gamma_2+\beta+1)-r_i^{[j]}\le0.
  \]

证明使用签名关系 \(Az-ct=Az-ct_12^d-ct_0\)、hint 对 HighBits 的改变以及签名生成阶段的 LowBits 范数界。由此可见，**“真实 \(t_0\) 满足约束”的存在性来自签名生成数学，而不是来自 LP 求解器。** [paper_uncompressing_dilithium_crypto2025](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/paper_uncompressing_dilithium_crypto2025.pdf "citation")，PDF 第 11–12 页，Proposition 2 及证明。

### 对当前审查的直接影响

- 命题对象是诚实签名算法的输出；不能未经论证就把任意字节串或来源不明的缓存行视为满足命题前提。
- \(h=0\) 与 \(h=1\) 都提供信息。当前只保留非零 hint 位置，是论文泄露集合的一个子集，而不是全部。
- 独立复核必须重新推导 `LowBits` 的模 \(q\) 边界和 \((-ct_0)\) 的 negacyclic 系数符号；仅让被测实现自洽，不足以证明 H。

## 2. 可证明恢复与启发式恢复不能混为一谈

### Algorithm 5：论文的可证明路线

论文采用“收集—猜测—过滤—重复”的多面体收缩思路，并以直径计算判断何时可以舍入恢复。Proposition 4 在其分布和包含假设下声明以概率 1 有限终止并恢复一个 \(t_0\) 多项式。其直接障碍是：每次 `calculate_diam` 需要求解 \(2\times256=512\) 个 LP，且每个 LP 可能含数十万条不等式，因此论文自己认为该路线实际开销过大。 [paper_uncompressing_dilithium_crypto2025](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/paper_uncompressing_dilithium_crypto2025.pdf "citation")，PDF 第 20–21 页，Algorithm 5、Proposition 4、Remark 12。

### Algorithm 6：论文实验采用的启发式路线

实际实验不再逐步精确计算直径，而是人为选择半径序列 \((C_i)\) 和不等式步长序列 \((\delta_i)\)。论文 Remark 13 明确指出：若选择不当，真实 \(t_0\) 可能不在假设的 \(B_\infty(\tilde t_0,C)\) 中，后续过滤会导致候选偏离真值，甚至产生不可行 LP。 [paper_uncompressing_dilithium_crypto2025](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/paper_uncompressing_dilithium_crypto2025.pdf "citation")，PDF 第 22 页，Algorithm 6、Remark 13。

因此，下列推断均不成立：

- LP 有解 ⇒ 真值仍满足全部原始约束；
- 相邻候选变化很小 ⇒ 已证明整数唯一；
- 启发式实验多次成功 ⇒ 任意密钥和参数序列都必然成功；
- 找到一个合法候选 ⇒ 已证明它就是原始密钥中的 \(t_0\)。

## 3. 论文实验证据的原始数字与条件

论文使用 Dilithium 参考实现生成签名、`lp_solve` 解 LP，实验机器为 Intel Core i7-10850H 2.70 GHz 笔记本。Dilithium-2 的两种方法报告的是前 10 个 KAT 密钥的平均结果；详细表中的时间包含签名生成和 LP 求解。 [paper_uncompressing_dilithium_crypto2025](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/paper_uncompressing_dilithium_crypto2025.pdf "citation")，PDF 第 22–24 页，第 5 节。

| 参数集与方法 | Signatures | Recovery probability | Average time | Median time | 原表位置 |
|---|---:|---:|---:|---:|---|
| Dilithium-2，方法 1 | 474 026 | 1 | 1h13m10s | 1h12m55s | Table 5 |
| Dilithium-2，方法 2 | 179 354 | 1 | 1h26m53s | 1h24m8s | Table 7 |
| Dilithium-3 | 523 534 | 1 | 1h 30min 05sec | 1h 30min 33sec | Table 9 |
| Dilithium-5 | 513 106 | 1 | 3h 21min 23sec | 3h 22min 52sec | Table 10 |

以上数值按正式版表格转录。摘要的“200 000–500 000 signatures”是概括性范围，不能覆盖表格中的所有精确值，也不是数学上下限。论文结论还明确提到 Dilithium-2 在实验中少于 200 000 个签名即可恢复。 [paper_uncompressing_dilithium_crypto2025](C:/Users/DELL/Documents/kimi/tasks/2026-09-08/16-40-18-b5d7c65d/h3c-12700/paper_uncompressing_dilithium_crypto2025.pdf "citation")，PDF 第 23–26 页，Tables 5、7、9、10 及 Conclusion。

**不能外推的部分：**这些结果依赖论文的完整不等式来源、过滤序列、参考实现、KAT 密钥和实验机器。当前实现只使用非零 hint 子集，且数值环境不同，因此不能把上表直接转换为本地的预期签名量、运行时间或成功率。

## 4. 当前科学瓶颈应如何重新表述

当前问题不是“再增加多少 LP 行”，而是按顺序回答三个独立问题：

1. **泄露有效性：**每条公开约束是否真的属于 Proposition 2 对真实 \(t_0\) 给出的合法集合？这需要独立数学与来源审计。
2. **整数可恢复性：**在明确约束全集内，真实整数点是否唯一，或某坐标是否具有唯一合法值？这与浮点候选是否稳定无关。
3. **实际可计算性：**即使前两项成立，现有公开算法能否在声明资源内给出可独立认证的解？超时或数值未完成只回答这一项，不能反推前两项失败。

刚完成的合成反例进一步说明：若全局整数解存在性 H 未成立，单坐标区间中的唯一整数可能只是一个无合法扩展的数值，不能称为秘密恢复。这使**公开约束有效性与存在性证明**成为当前最先需要补齐的证据，而不是继续扩大软件测试。

## 5. 结论边界

本文支持的结论是：论文已经给出可复核的 \(t_0\) 泄露数学、一个理论可证明但昂贵的算法，以及一个在其实验条件下成功的启发式实现。本文不支持“当前公开缓存已经有效”“当前盲 \(t_0\) 已可恢复”或“完整 \(s_1\) 即将恢复”的结论。

下一阶段最有价值的单一工作，是对 Proposition 2 到本地公开行的映射做独立静态证明审计，并明确哪些结论已证明、哪些只是实现假设；不需要先启动新计算实验。

## 参考文献

AZEVEDO-OLIVEIRA P, VIERA A C, COGLIATI B, et al. Uncompressing Dilithium’s Public Key[C]//Advances in Cryptology – CRYPTO 2025. Cham: Springer, 2025: 417–443. DOI: 10.1007/978-3-032-01855-7_14.
