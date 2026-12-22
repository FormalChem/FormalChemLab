# FormalChemLab

[English](README.md) | 简体中文

[![CI](https://github.com/FormalChem/FormalChemLab/actions/workflows/ci.yml/badge.svg)](https://github.com/FormalChem/FormalChemLab/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.11%2B-blue)](pyproject.toml)
[![Version](https://img.shields.io/badge/Version-2.0.0-blue)](docs/architecture_v2.0.md)
[![License](https://img.shields.io/badge/License-Apache--2.0-green)](LICENSE)

**FormalChemLab `v2.0.0`**（包版本保持 `2.0.0`，已完整集成 `v3` 公开契约、台架安全投影派发编译与防重放湿实验回流子系统）是 FormalChem 生态中面向实验环节的形式化方法软件包，提供精确有理数契约、面向电化学池、脉冲 MEA 运行、固定床热反应器与 XDL 合成的静态协议即证明（protocol-as-proof）编译器、不确定性、证伪、护栏与运行时过滤引擎，以及 Lean 4 `v4.36.0` 验证桥接。它通过严格的 JSON Schema 边界与 `FormalChemGen` 及外部实验执行平台交换不可变、按内容寻址的 JSON sidecar 契约，各系统之间没有运行时耦合。架构与契约细则见 [v3 架构与契约参考](docs/architecture_v3.md) 与 [v2.0 架构与契约参考](docs/architecture_v2.0.md)。

## 为什么选择 FormalChemLab？

- **精确 `Fraction` 有理数运算与 29 个严格 JSON Schema。** 契约采用 26 关键字受限 JSON Schema Draft 2020-12 子集、精确 `{num, den}` 有理数编码（同时兼容冻结 `@1` 有理数文本）并统一设置 `additionalProperties: false`，拒绝二进制浮点数，覆盖 `14` 个冻结 `@1`（`schemas/v1/`，与 `v1.0.0` 逐字节一致）、`11` 个 `@2`（`schemas/v2/`）与 `4` 个新增公开 `v3` 契约（`schemas/v3/`）；跨仓 `canonical_vectors.json` 与 `FormalChemGen` 逐字节一致。
- **静态协议即证明编译器与 `v3` 台架投影、防重放回流引擎。** `electrochem_cell`、`reactor_thermal` 与 `synthesis_xdl` 在执行前检查操作顺序、电压、电流密度、温度、压力、驻留时间与时间上限，对不安全的 SOP 以明确故障名拒绝（`missing_safe_shutdown`、`missing_depressurize_and_cool`、`voltage_limit_violation` 等），且不驱动任何硬件执行机构。新增的 `engines/dispatch/` 实现正向台架能力投影、强制域编译器重验、4 摘要重绑定与保判别力编译；`engines/wetlab/` 实现防重放湿实验回流校验与严格分级证伪（区分硬界逆否证伪与统计覆盖不一致）。
- **零耦合跨仓 sidecar 桥接与自动化 `ChemlibCatalog`。** `system_ref@2`、`experiment_observation@2`、`discovery_feedback@2`、`protocol_ag_contract@2` 及 `v3` 执行交接契约均以经校验的 JSON 跨越仓库与平台边界；一致性对账报告物料不匹配、屏障缺口与逐对不相容证据，不给出兼容性结论。自动化目录刷新工具（`bridge/refresh_catalog.py`）维护的 `ChemlibCatalog` 覆盖 `577` 个固定版本模块（`215` 个 `FormalChem/chemlib v0.20.0 @ ac0b7dfe` + `362` 个 `FormalChem/FormalChem @ 809c325a`），100% 保留 `521` 条 `ChemPaperLib.*` 历史别名，并将 `25` 条核心引用归属更新为 `19` 个 `chemlib` + `6` 个 `formalchem`。
- **如实的可行性原型范围与显式 `lean_status` / `not_run` 标注。** 每份输出的证书都记录 `lean_status`（静态 CLI 编译为 `not_run`）；当前实测湿实验数据为 `lab_measured = 0`，`SafeFalsify-LabBench` 为纯合成 `fixture:` 基线；保留的 `v1.0` `Modules 1–5` 原型包含 `245` 条经审计的 Lean 4 `v4.36.0` 定理，不宣称工业安全认证。

## 60 秒快速上手（CLI 与 Python API）

```bash
git clone https://github.com/FormalChem/FormalChemLab.git
cd FormalChemLab
uv sync
```

`uv sync` 安装 Python 3.11+ 及唯一运行时依赖 `jsonschema>=4.23`；`pip install -e .` 可在不安装 `uv` 的情况下安装同一软件包与 `formalchemlab` 命令。

```bash
uv run formalchemlab info
uv run formalchemlab demo-protocol --domain fixed-bed --out outputs/demo_bed
uv run formalchemlab validate outputs/demo_bed/protocol_cert.json
```

- `info` 输出包版本、29 份 Schema 分布、固定 `ChemlibCatalog` 模块数与协议域；`info --json` 新增 `catalog_meta` 字段以输出目录元数据。
- `demo-protocol` 接受 `--domain electrochem`、`--domain pulsed` 或 `--domain fixed-bed`。每个领域都会编译 `protocol_spec@2`、`protocol_cert@2` 与 `protocol_ag_contract@2`，校验全部三份契约，并演示静态故障拒绝（`electrochem` 与 `pulsed` 为 `missing_safe_shutdown`，`fixed-bed` 为 `missing_depressurize_and_cool`）。
- `--out DIR` 写入 `protocol_spec.json`、`protocol_cert.json` 与 `protocol_ag_contract.json`；所有子命令均支持 `--json` 输出机器可读结果。
- `validate` 校验 FormalChemLab 契约（可选 `--system-id`）以及外部的 `FormalChemGen` `system_ref@2` 文件。准备好 `FormalChemGen` 导出的 `system_ref@2` 文件后（可运行示例见 [docs/quickstart.md](docs/quickstart.md)），可执行 `uv run formalchemlab reconcile <system_ref.json> outputs/demo_bed/protocol_ag_contract.json` 完成跨仓对账。

`formalchemlab info` 实测输出：

```text
FormalChemLab 2.0.0
Schemas: 14 v1 + 11 v2 + 4 v3 = 29
Pinned Chemlib modules: 577
Protocol domains: electrochem_cell, reactor_thermal, synthesis_xdl
```

`demo-protocol` 与 `validate` 示例输出：

```text
fixed-bed: compiled_safe (static checks, provenance: simulated_benchmark, Lean: not_run)
Validated: protocol_spec@2, protocol_cert@2, protocol_ag_contract@2
Rejected fault: missing_depressurize_and_cool
```

### `v3` 执行交接与湿实验回流 CLI 子命令

在保留全部既有命令的基础上，`formalchemlab` 新增以下五个 `v3` 子命令（完整参数与契约示例见 [v3 架构与契约参考](docs/architecture_v3.md) 与 [docs/quickstart.md](docs/quickstart.md)）：

- **`protocol-compile`**（`formalchemlab protocol-compile --domain {electrochem_cell,reactor_thermal} --inputs INPUTS_JSON [--out DIR] [--json]`）：从 JSON 输入包编译 `protocol_spec@2`、`protocol_cert@2` 与 `protocol_ag_contract@2`，按与 `engines/dispatch/_binding.py` 一致的规则剥离派发上下文元数据键，拒绝未知键与私有路径字段，并依据 `system_id` 校验全部三份 `@2` 记录。
- **`dispatch-compile`**：执行正向台架能力投影（结合 `bench_capability@1`）、强制域编译器重验与 4 摘要重绑定，依据 16 项封闭原因码与 `blocked > draft_only > dispatchable` 优先级生成 `protocol_dispatch_package@1`，强制固定 `can_auto_dispatch=false` 与 `requires_human_approval=true`，并执行保判别力校验。
- **`wetlab-validate`**：校验外部实验执行平台回传的 `wetlab_return_bundle@1` 结构、SHA-256 摘要、签字元数据与卫生约束（默认 `allow_test_fixtures=False`）。
- **`wetlab-ingest`**（`formalchemlab wetlab-ingest BUNDLE_JSON --license LICENSE [--custody-ref CUSTODY_REF] [--verified-at ISO] [--allow-test-fixtures] [--out-dir DIR] [--json]`）：对 `wetlab_return_bundle@1` 执行校验接收并产出 `experiment_observation@2` 记录与 `wetlab_intake_receipt@1`（默认 `allow_test_fixtures=False`，不提供 `include_quarantined` 旁路）；`--verified-at` 时钟覆盖必须同时显式指定 `--allow-test-fixtures`（否则直接抛出 `ValueError` 拒收），以支持离线合成夹具的确定性 `receipt_id` 复现。
- **`wetlab-falsify`**（`formalchemlab wetlab-falsify BUNDLE_JSON [--allow-test-fixtures] [--out-dir DIR] [--json]`）：在精确有理数区间（`models` 及可选 `designs`）上执行绑定接收回执的分级证伪（`falsify_wetlab_observations`），产出 `discrepancy_cert@2`、`falsification_oed@2` 与 `discovery_feedback@2`，严格区分硬界逆否证伪（`falsified_ref_ids`）与统计覆盖张力（仅标记 `inconsistent_at_coverage`）；强拒绝 JSON 载荷内的 `allow_unattested_fixture_simulation` 键，测试夹具模拟权限仅由 CLI 参数 `--allow-test-fixtures` 控制（默认 `False`）。

### Python API 示例

```python
from formalchemlab import compile_fixed_bed_protocol, reactor_thermal as rt, validate_contract

fixed = dict(temperature_K=543, pressure_bar=90, space_velocity_per_h=35000)
steps = [rt.catalyst_reduction(673, 300, 1), rt.pressurize_reactor(90),
         rt.fixed_bed_catalysis(**fixed, duration_s=60), rt.depressurize_and_cool()]
spec, cert, ag = compile_fixed_bed_protocol(
    steps, system_id="bed-demo", spec_id="bed-spec", cert_id="bed-cert", contract_id="bed-ag",
    provenance_tier="simulated_benchmark", operating_setpoints=fixed,
    feed_material_ids=["CO2", "H2"], catalyst_material_ids=["CuMn_Al2O3"],
    bed_temp_K=(540, 550), temp_ceiling_K=560, reduction_temp_ceiling_K=673,
    reactor_pressure_bar=(85, 95), pressure_ceiling_bar=100, max_thermal_drive_K=20,
    horizon_s=120, dwell_s=30)
assert cert["verdict"] == "compiled_safe" and ag["schema"] == "protocol_ag_contract@2"
for record in (spec, cert, ag):
    validate_contract(record, system_id="bed-demo")
```

## 在 FormalChem 生态中的位置

```mermaid
flowchart LR
    CHEMLIB["FormalChem/chemlib 与 FormalChem/FormalChem (只读 Lean 4 库, 577 固定模块)"]
    GEN["FormalChemGen (反演, 鲁棒优化, OED, 报告, Lean 证书)"]
    SIDECARS["不可变 @2 JSON sidecar (system_ref@2, experiment_observation@2, discovery_feedback@2, protocol_ag_contract@2)"]
    LAB["FormalChemLab (29 份契约注册表, 协议编译器, 验证/派发/回流引擎, Lean 4 桥接)"]
    V3BOUNDARY["v3 公开执行交接契约 (bench_capability@1, protocol_dispatch_package@1, wetlab_return_bundle@1, wetlab_intake_receipt@1)"]
    EXEC["外部实验执行平台 (人工审批与物理实验执行)"]
    CHEMLIB -->|"预编译 .olean 与目录索引"| GEN
    CHEMLIB -->|"固定版本 ChemlibCatalog"| LAB
    GEN -->|"导出契约"| SIDECARS
    SIDECARS -->|"接收契约"| GEN
    SIDECARS -->|"导入契约"| LAB
    LAB -->|"导出契约"| SIDECARS
    LAB -->|"dispatch-compile (requires_human_approval=true)"| V3BOUNDARY
    V3BOUNDARY -->|"下发待审批协议包"| EXEC
    EXEC -->|"回传台架能力与实验数据包"| V3BOUNDARY
    V3BOUNDARY -->|"wetlab-validate / wetlab-ingest / wetlab-falsify"| LAB
```

`FormalChemGen`、`FormalChemLab` 与外部实验执行平台之间没有 Python 运行时导入耦合；每条跨仓库记录都按显式 Schema 校验，并以规范化 JSON 的 SHA-256 摘要锚定，跨仓 `canonical_vectors.json` 与 `FormalChemGen` 逐字节一致。

## 核心能力与契约范围（`v2.0.0`，集成 `v3` 子系统）

| 分层 | 模块数 | 职责 |
| --- | :---: | --- |
| `core` | 8 | 精确 `Fraction` 有理数、区间、有理线性代数、平方根界、细分、有理 `exp`/`ln` 包络与 Gronwall 界 |
| `contracts` | 7 | 29 个 Schema 的 `SchemaRegistry`、26 关键字受限 Draft 2020-12 校验、SHA-256 锚定、无损 `migrate_v1_to_v2` / `recover_v1`、`v3` 契约注册与 `verify_contracts`（唯一导入 `jsonschema` 的分层） |
| `assumptions` | 2 | `AssumptionLedger` 快照、上游假设命名空间绑定与防弱化差异检查 |
| `bridge` | 8 | `FormalChemGen` sidecar 读取与对账、OpenAlex 逐对反证收集、自动化 `ChemlibCatalog`（`bridge/refresh_catalog.py`）与 Lean 实例验证器 |
| `engines` | 25 | 不确定性、证伪/OED、护栏、运行时监控引擎、协议编译器（`electrochem_cell`、`reactor_thermal`、`synthesis_xdl`、ChemSOP-IR、rulebase、Lean 输出器），以及新增 `engines/dispatch/`（正向台架安全投影与保判别力编译）与 `engines/wetlab/`（防重放湿实验回流校验与分级证伪） |
| `adapters` | 6 | 与数据集无关的 CSV 动力学、极化与时间序列适配器、extxyz MLIP 帧与有界 XDL 协议提取 |
| `cli` 门面 | 3 | 公开包导出（`__init__.py`）、`formalchemlab` 命令（`cli.py`）与 `python -m formalchemlab`（`__main__.py`） |

`contracts` 之外的全部代码仅使用 Python 标准库；`engines` 禁止导入 `bridge`；全部 `59` 个模块的导入图无环，并由 `verify_contracts.py` 持续检查。

| 契约范围 | 数量 | 内容 |
| --- | :---: | --- |
| 冻结的 `@1` 基线（`schemas/v1/`） | 14 | Module 0 核心（`6`）、Module 3 护栏（`2`）、Module 4 协议（`3`）、Module 5 过滤与回退（`3`）；与标签 `v1.0.0` 逐字节一致 |
| 增量的 `@2` 契约（`schemas/v2/`） | 11 | `assumption_ledger@2`、`experiment_observation@2`、`discrepancy_cert@2`、`falsification_oed@2`、`guardrail_cert@2`、`runtime_monitor_cert@2`、`protocol_spec@2`、`protocol_cert@2`、`protocol_ag_contract@2`、`fallback_event@2`、`discovery_feedback@2` |
| 新增公开 `v3` 契约（`schemas/v3/`） | 4 | `bench_capability@1`、`protocol_dispatch_package@1`、`wetlab_return_bundle@1`、`wetlab_intake_receipt@1` |

| 协议包 | 入口 | 静态检查 |
| --- | --- | --- |
| `electrochem_cell` | `compile_electrochem_protocol`；`pulsed_chronoamperometry`、`lsv_polarization`、`chronopotentiometry`、`eis_sweep`、`safe_cell_shutdown` | 加液 → 电极预调 → 测量步骤 → 安全关机的顺序、电压窗口与上限、电流密度上限、脉冲电位区分、驻留时间与时间上限 |
| `reactor_thermal` | `compile_fixed_bed_protocol`；`catalyst_reduction`、`pressurize_reactor`、`fixed_bed_catalysis`、`depressurize_and_cool` | 还原 → 升压 → 催化保持 → 降压冷却的顺序、床层温度与压力窗口、GHSV 设定一致、还原温度上限、驻留时间、时间上限与 `max_thermal_drive_K` |
| `synthesis_xdl` | `synthesis_xdl.parse_xdl` 与 ChemSOP-IR rulebase | 有界（`<= 300000` 字节）、不执行步骤的 XDL 降级，包含容器容量、物料库存与不相容检查 |

## 文档导航

| 目标 | 文档 |
| --- | --- |
| `v3` 架构、契约、台架派发与回流参考（主入口） | [v3 架构与契约参考](docs/architecture_v3.md) |
| CLI 与 API 动手操作（教程） | [5 分钟快速入门与 CLI/API 指南](docs/quickstart.md) |
| `v2.0` 分层、schema、编译器与验证契约（参考） | [v2.0 架构与契约参考](docs/architecture_v2.0.md) |
| 完整文档中心与 v1.0 里程碑档案 | [文档中心](docs/README.md) |
| 已完成与规划中的能力 | [路线图](ROADMAP.md)、[主题研究路线](roadmap/README.md) |
| 治理、决策与贡献规范 | [治理](GOVERNANCE.md)、[决策机制](DECISION_MAKING.md)、[贡献指南](CONTRIBUTING.md) |
| AI 辅助验证政策与评审门槛 | [AI 政策](AI-POLICY.md)、[评审清单](review/rubrics/README.md) |

## 验证、`SafeFalsify-LabBench` 与已完成的 `v1.0` 基准

### 契约与仓库完整性验证

```bash
uv run python -B -m formalchemlab.contracts.verify_contracts
```

该验证入口覆盖：
- `14` 个冻结 `@1` schema 与 `v1.0.0` 逐字节一致；
- `195` 条历史记录与 `8` 份对账样本的迁移和校验；
- `v2` 负例矩阵（`158` 项检查 / `655` 个映射字段）；
- `v3` 契约矩阵（`21` 个正例 / `162` 个负例 + `3` 组跨仓规范向量）；
- `59` 模块无环分层 DAG 与分层依赖边界（`engines` 不导入 `bridge`，仅 `contracts` 依赖 `jsonschema`）；
- `577` 模块固定 `ChemlibCatalog` 目录校验；
- 隔离 wheel 构建、解包内容校验与仓库卫生检查。

### `SafeFalsify-LabBench`（纯合成基准，`lab_measured = 0`）

```bash
uv run python -B benchmarks/v3_safe_falsify/run_safe_falsify_bench.py
```

`SafeFalsify-LabBench` 显式标记为 `synthetic_fixture_benchmark_only`（纯合成 `fixture:` 基准，`lab_measured = 0`），用于端到端回归测试 `v3` 协议安全拦截、保判别力投影、抗篡改回流校验与分级证伪逻辑，不代表真实物理实验性能：

| 评测维度 | 实测结果（纯合成 `fixture:` 基准） |
| --- | --- |
| 四域不安全协议拦截 | `12/12`（`100%`） |
| 安全协议误拦 | `0/8`（`0%`） |
| 硬阻断原因码覆盖 | `14/14` 全覆盖 |
| 台架故障注入拦截 | `40/40` 全拦截 |
| 判别力保护（分离度平均保留率 / 阻断准确率） | `47.50% -> 66.67%` / `60% -> 100%` |
| 红队湿实验异常拒收 | `7/7` |
| 统计区间假证伪率 | `0/16`（`0%`） |
| 硬界违背真证伪率 | `4/4`（`100%`） |
| CLI 端到端流程 | `4/4` 通过 |
| 跨引擎 CLI 互操作（`cli.interop`） | 已在 `run_safe_falsify_bench.py` 中验证（覆盖 `protocol-compile`、`wetlab-ingest --verified-at` 时钟覆盖拒收与确定性 `receipt_id` 复现，以及 `wetlab-falsify` 默认测试夹具拒收与显式授权证伪；连续重跑逐字节一致，`8,951` 字节，`lab_measured = 0`） |

### 已完成的 `v1.0` 可行性原型基准（Modules 1–5）

保留在 `modules/` 下的 `v1.0` 可行性原型基准套件包含五个模块、共 `245` 条经审计的 Lean 4 `v4.36.0` 定理，均可在 CPU 上从受跟踪的数据切片（单文件 `<= 300 KB`）端到端复现。完整链接、复现命令与保真度评审见 [docs/README.md](docs/README.md)。

| 模块 | 范围 | 经审计的 Lean 4 定理数 | 链接 |
| --- | --- | :---: | --- |
| Module 1 | 测量不确定性、区间算术与模型偏差 | `36` | [README](modules/m1_uncertainty/README.md) |
| Module 2 | 逆否证伪与可区分最优实验设计 | `50` | [README](modules/m2_falsification_oed/README.md) |
| Module 3 | 化学基础模型与 MLIP 的物理护栏 | `64` | [README](modules/m3_physics_guardrails/README.md) |
| Module 4 | 协议即证明化学 SOP 编译器与 A–G 交接 | `59` | [README](modules/m4_protocol_as_proof/README.md) |
| Module 5 | 在线安全过滤与运行时残差监控 | `36` | [README](modules/m5_online_safety_filters/README.md) |

```bash
cd modules/<module_dir>
uv sync
uv run python scripts/reproduce.py
```

## 如实边界、可行性原型范围与许可

FormalChemLab `v2.0.0`（含 `v3` 公开契约与执行子系统）以及 `Modules 1–5` 套件是在已声明的物理假设、操作窗口、传感器噪声模型与受限数据切片范围内验证的可复现软件与可行性原型。当前显式边界与 `not_run` 范围如下：

- **实测湿实验数据量**：`lab_measured = 0`；`SafeFalsify-LabBench` 全部样本均为合成 `fixture:` 数据。
- **当前明确为 `not_run` 的环节**：真实湿实验执行、物理仪器联调、外部真实签字身份核验与原始仪器文件保管（契约内显式标注 `verification_scope: "structural_and_digest_only_private_custody_required"`），以及 `v3` 协议端到端 Lean 4 证明，均尚未运行（`not_run`）。
- **安全责任边界**：本仓库的静态编译、台架投影与软件校验**不**构成全工况工业安全认证，也永远不能替代物理泄压装置、硬件联锁或现场环境健康与安全（EHS）资质认定。静态编译不驱动任何硬件执行机构，`protocol_dispatch_package@1` 始终要求人工审批（`can_auto_dispatch=false`、`requires_human_approval=true`），每份证书均如实标明 `lean_status`（`verified`、`failed` 或 `not_run`），不暗示未实际运行的内核证明覆盖。

本项目基于 [Apache License 2.0](LICENSE) 发布。
