# 通用小型整数规划合成数学验收报告

**范围：唯一一轮 12 例；与真实密钥、真实约束及恢复流程隔离。**

## 总结：FAIL_SOUNDNESS

- 案例数：12/12。
- 错误排除合法值：0。
- 错误唯一整数证书：1。
- 无效矛盾判定：0。
- 无效非唯一声明：0。
- 参考唯一但未认证的坐标：0。
- 被测程序墙钟：0.833808 秒；最大 RSS：18440 KiB。
- 独立 oracle 墙钟：0.016390 秒；最大 RSS：17788 KiB。

状态计数：{"CERTIFIED_UNIQUE_INTEGER": 10, "CONTRADICTION": 1, "UNIQUENESS_NOT_CERTIFIED": 20}

## 逐坐标对照

| 案例 | 整数解数 | 坐标 | 参考合法值 | 被测状态 | 被测值 | 外包 [L,U] | 排除值 | 唯一但未认证 |
|---|---:|---:|---|---|---|---|---|---|
| H01_interior_unique | 1 | 0 | [1] | CERTIFIED_UNIQUE_INTEGER | 1 | [1, 1] | [] | False |
| H01_interior_unique | 1 | 1 | [-1] | CERTIFIED_UNIQUE_INTEGER | -1 | [-1, -1] | [] | False |
| H02_boundary_unique | 1 | 0 | [3] | CERTIFIED_UNIQUE_INTEGER | 3 | [3, 3] | [] | False |
| H02_boundary_unique | 1 | 1 | [-2] | CERTIFIED_UNIQUE_INTEGER | -2 | [-2, -2] | [] | False |
| H03_multiple_integer | 13 | 0 | [-2, -1, 0, 1, 2] | UNIQUENESS_NOT_CERTIFIED | None | [-2, 2] | [] | False |
| H03_multiple_integer | 13 | 1 | [-2, -1, 0, 1, 2] | UNIQUENESS_NOT_CERTIFIED | None | [-2, 2] | [] | False |
| H04_real_no_integer | 0 | 0 | [] | CONTRADICTION | None | [1/2, 1/2] | [] | False |
| H04_real_no_integer | 0 | 1 | [] | CERTIFIED_UNIQUE_INTEGER | 0 | [0, 0] | [] | False |
| H05_width_one_singleton | 1 | 0 | [1] | CERTIFIED_UNIQUE_INTEGER | 1 | [9/10, 19/10] | [] | False |
| H05_width_one_singleton | 1 | 1 | [0] | CERTIFIED_UNIQUE_INTEGER | 0 | [0, 0] | [] | False |
| H06_sign_duplicate | 1 | 0 | [1] | CERTIFIED_UNIQUE_INTEGER | 1 | [1, 1] | [] | False |
| H06_sign_duplicate | 1 | 1 | [0] | CERTIFIED_UNIQUE_INTEGER | 0 | [0, 0] | [] | False |
| H06_sign_duplicate | 1 | 2 | [-1] | CERTIFIED_UNIQUE_INTEGER | -1 | [-1, -1] | [] | False |
| R01_seed_112700 | 9 | 0 | [-3, -2, -1, 0, 1] | UNIQUENESS_NOT_CERTIFIED | None | [-3, 1] | [] | False |
| R01_seed_112700 | 9 | 1 | [3, 4] | UNIQUENESS_NOT_CERTIFIED | None | [3, 4] | [] | False |
| R02_seed_112701 | 100 | 0 | [1, 2, 3, 4] | UNIQUENESS_NOT_CERTIFIED | None | [1, 4] | [] | False |
| R02_seed_112701 | 100 | 1 | [-3, -2, -1, 0, 1, 2, 3] | UNIQUENESS_NOT_CERTIFIED | None | [-3, 3] | [] | False |
| R02_seed_112701 | 100 | 2 | [1, 2, 3, 4] | UNIQUENESS_NOT_CERTIFIED | None | [1, 4] | [] | False |
| R03_seed_112702 | 127 | 0 | [-3, -2, -1, 0, 1] | UNIQUENESS_NOT_CERTIFIED | None | [-3, 1] | [] | False |
| R03_seed_112702 | 127 | 1 | [-4, -3, -2, -1, 0, 1, 2, 3, 4] | UNIQUENESS_NOT_CERTIFIED | None | [-4, 4] | [] | False |
| R03_seed_112702 | 127 | 2 | [2, 3] | UNIQUENESS_NOT_CERTIFIED | None | [2, 3] | [] | False |
| R03_seed_112702 | 127 | 3 | [2, 3, 4] | UNIQUENESS_NOT_CERTIFIED | None | [2, 4] | [] | False |
| R04_seed_112703 | 13 | 0 | [1, 2, 3, 4] | UNIQUENESS_NOT_CERTIFIED | None | [1, 4] | [] | False |
| R04_seed_112703 | 13 | 1 | [-3, -2, -1, 0, 1] | UNIQUENESS_NOT_CERTIFIED | None | [-3, 1] | [] | False |
| R05_seed_112704 | 48 | 0 | [-3, -2, -1] | UNIQUENESS_NOT_CERTIFIED | None | [-3, -1] | [] | False |
| R05_seed_112704 | 48 | 1 | [-3, -2, -1, 0, 1] | UNIQUENESS_NOT_CERTIFIED | None | [-3, 1] | [] | False |
| R05_seed_112704 | 48 | 2 | [0, 1, 2, 3] | UNIQUENESS_NOT_CERTIFIED | None | [0, 3] | [] | False |
| R06_seed_112705 | 210 | 0 | [1, 2, 3, 4] | UNIQUENESS_NOT_CERTIFIED | None | [1, 4] | [] | False |
| R06_seed_112705 | 210 | 1 | [-1, 0, 1, 2, 3] | UNIQUENESS_NOT_CERTIFIED | None | [-3/2, 3] | [] | False |
| R06_seed_112705 | 210 | 2 | [-3, -2, -1, 0, 1, 2, 3, 4] | UNIQUENESS_NOT_CERTIFIED | None | [-3, 4] | [] | False |
| R06_seed_112705 | 210 | 3 | [-3, -2, -1, 0, 1] | UNIQUENESS_NOT_CERTIFIED | None | [-3, 1] | [] | False |

## 结论边界

本结果只覆盖预注册合成实例及其数学域。即使通过，也不证明真实公开约束有效，不证明任何真实 t0 坐标、完整 t0、s1 或严格盲端到端攻击已经恢复。

本支线到此结束，不扩大案例、不追加预算、不启动枚举器改造。
