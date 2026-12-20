# FormalChemLab

[English](README.md) | 简体中文

[![CI](https://github.com/FormalChem/FormalChemLab/actions/workflows/ci.yml/badge.svg)](https://github.com/FormalChem/FormalChemLab/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.11%2B-blue)](pyproject.toml)
[![Version](https://img.shields.io/badge/Version-2.0.0-blue)](docs/architecture_v2.0.md)
[![License](https://img.shields.io/badge/License-Apache--2.0-green)](LICENSE)

**FormalChemLab `v2.0.0`** 是 FormalChem 生态中面向实验环节的形式化方法软件包，提供精确有理数契约、面向电化学池、脉冲 MEA 运行、固定床热反应器与 XDL 合成的静态协议即证明（protocol-as-proof）编译器、不确定性、证伪、护栏与运行时过滤引擎，以及 Lean 4 `v4.36.0` 验证桥接。它通过严格的 schema 边界与 `FormalChemGen` 交换不可变、按内容寻址的 JSON sidecar 契约，两者之间没有运行时耦合。

## 为什么选择 FormalChemLab？

- **精确 `Fraction` 有理数运算与 25 个严格 JSON schema。** 契约以规范化的既约整数对或冻结的 `@1` 有理数文本编码数值，统一设置 `additionalProperties: false`，拒绝二进制浮点数，并基于 JSON Schema Draft 2020-12 对 `14` 个冻结的 `@1` schema 与 `11` 个增量 `@2` schema 进行校验。
- **静态协议即证明编译器。** `electrochem_cell`、`reactor_thermal` 与 `synthesis_xdl` 在执行前检查操作顺序、电压、电流密度、温度、压力、驻留时间与时间上限，对不安全的 SOP 以明确故障名拒绝（`missing_safe_shutdown`、`missing_depressurize_and_cool`、`voltage_limit_violation` 等），且不驱动任何硬件执行机构。
- **零耦合的 `FormalChemGen` sidecar 桥接。** `system_ref@2`、`experiment_observation@2`、`discovery_feedback@2` 与 `protocol_ag_contract@2` 以经校验的 JSON 跨越仓库边界；一致性对账报告物料不匹配、屏障缺口与逐对不相容证据，不给出兼容性结论。固定版本的 `ChemlibCatalog` 跟踪 `521` 个 `FormalChem` `v0.5.0` 模块条目，并映射 `25` 条 `ChemPaperLib.*` 引用（`17` 个 `chemlib` 与 `8` 个 `formalchem`）。
- **如实的可行性原型范围与显式 `lean_status`。** 每份输出的证书都记录 `lean_status`（静态 CLI 编译为 `not_run`）；保留的 `v1.0` `Modules 0–5` 原型包含 `245` 条经审计的 Lean 4 `v4.36.0` 定理，不宣称工业安全认证。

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

- `demo-protocol` 接受 `--domain electrochem`、`--domain pulsed` 或 `--domain fixed-bed`。每个领域都会编译 `protocol_spec@2`、`protocol_cert@2` 与 `protocol_ag_contract@2`，校验全部三份契约，并演示静态故障拒绝（`electrochem` 与 `pulsed` 为 `missing_safe_shutdown`，`fixed-bed` 为 `missing_depressurize_and_cool`）。
- `--out DIR` 写入 `protocol_spec.json`、`protocol_cert.json` 与 `protocol_ag_contract.json`；所有子命令均支持 `--json` 输出机器可读结果。
- `validate` 校验 FormalChemLab 契约（可选 `--system-id`）以及外部的 `FormalChemGen` `system_ref@2` 文件。准备好 `FormalChemGen` 导出的 `system_ref@2` 文件后（可运行示例见 [docs/quickstart.md](docs/quickstart.md)），可执行 `uv run formalchemlab reconcile <system_ref.json> outputs/demo_bed/protocol_ag_contract.json` 完成跨仓对账。

```text
FormalChemLab 2.0.0
Schemas: 14 @1 + 11 @2 = 25
Pinned Chemlib modules: 521
Protocol domains: electrochem_cell, reactor_thermal, synthesis_xdl
fixed-bed: compiled_safe (static checks, provenance: simulated_benchmark, Lean: not_run)
Validated: protocol_spec@2, protocol_cert@2, protocol_ag_contract@2
Rejected fault: missing_depressurize_and_cool
```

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
    CHEMLIB["FormalChem/chemlib (只读 Lean 4 库, 预编译 .olean)"]
    GEN["FormalChemGen (反演, 鲁棒优化, OED, 报告, Lean 证书)"]
    SIDECARS["不可变 JSON sidecar (system_ref@2, experiment_observation@2, discovery_feedback@2, protocol_ag_contract@2)"]
    LAB["FormalChemLab (契约注册表, 协议编译器, 验证引擎, Lean 4 桥接)"]
    CHEMLIB -->|"预编译 .olean 模块"| GEN
    GEN -->|"导出契约"| SIDECARS
    SIDECARS -->|"接收契约"| GEN
    SIDECARS -->|"导入契约"| LAB
    LAB -->|"导出契约"| SIDECARS
```

`FormalChemGen` 与 `FormalChemLab` 之间没有 Python 导入关系；每条跨仓库记录都按显式 schema 校验，并以规范化 JSON 的 SHA-256 摘要锚定。

## 核心能力与契约范围（`v2.0.0`）

| 分层 | 模块数 | 职责 |
| --- | :---: | --- |
| `core` | 8 | 精确 `Fraction` 有理数、区间、有理线性代数、平方根界、细分、有理 `exp`/`ln` 包络与 Gronwall 界 |
| `contracts` | 5 | 25 个 schema 的 `SchemaRegistry`、Draft 2020-12 校验、SHA-256 锚定、无损 `migrate_v1_to_v2` / `recover_v1` 与 `verify_contracts`（唯一导入 `jsonschema` 的分层） |
| `assumptions` | 2 | `AssumptionLedger` 快照、上游假设命名空间绑定与防弱化差异检查 |
| `bridge` | 6 | `FormalChemGen` sidecar 读取与对账、OpenAlex 逐对反证收集、固定版本 `ChemlibCatalog` 与 Lean 实例验证器 |
| `engines` | 14 | 不确定性、证伪/OED、护栏、运行时监控引擎与协议编译器（`electrochem_cell`、`reactor_thermal`、`synthesis_xdl`、ChemSOP-IR、rulebase、Lean 输出器） |
| `adapters` | 6 | 与数据集无关的 CSV 动力学、极化与时间序列适配器、extxyz MLIP 帧与有界 XDL 协议提取 |
| `cli` facade | 3 | 公开包导出（`__init__.py`）、`formalchemlab` 命令（`cli.py`）与 `python -m formalchemlab`（`__main__.py`） |

`contracts` 之外的全部代码仅使用 Python 标准库；`44` 个模块的导入图无环，并由 `verify_contracts.py` 检查。

| 契约范围 | 数量 | 内容 |
| --- | :---: | --- |
| 冻结的 `@1` 基线（`schemas/v1`） | 14 | Module 0 核心（`6`）、Module 3 护栏（`2`）、Module 4 协议（`3`）、Module 5 过滤与回退（`3`）；与标签 `v1.0.0` 逐字节一致 |
| 增量的 `@2` 契约（`schemas/v2`） | 11 | `assumption_ledger@2`、`experiment_observation@2`、`discrepancy_cert@2`、`falsification_oed@2`、`guardrail_cert@2`、`runtime_monitor_cert@2`、`protocol_spec@2`、`protocol_cert@2`、`protocol_ag_contract@2`、`fallback_event@2`、`discovery_feedback@2` |

| 协议包 | 入口 | 静态检查 |
| --- | --- | --- |
| `electrochem_cell` | `compile_electrochem_protocol`；`pulsed_chronoamperometry`、`lsv_polarization`、`chronopotentiometry`、`eis_sweep`、`safe_cell_shutdown` | 加液 → 电极预调 → 测量步骤 → 安全关机的顺序、电压窗口与上限、电流密度上限、脉冲电位区分、驻留时间与时间上限 |
| `reactor_thermal` | `compile_fixed_bed_protocol`；`catalyst_reduction`、`pressurize_reactor`、`fixed_bed_catalysis`、`depressurize_and_cool` | 还原 → 升压 → 催化保持 → 降压冷却的顺序、床层温度与压力窗口、GHSV 设定一致、还原温度上限、驻留时间、时间上限与 `max_thermal_drive_K` |
| `synthesis_xdl` | `synthesis_xdl.parse_xdl` 与 ChemSOP-IR rulebase | 有界（`<= 300000` 字节）、不执行步骤的 XDL 降级，包含容器容量、物料库存与不相容检查 |

## 文档导航

| 目标 | 文档 |
| --- | --- |
| CLI 与 API 动手操作（教程） | [5 分钟快速入门与 CLI/API 指南](docs/quickstart.md) |
| 分层、schema、编译器与验证契约（参考） | [v2.0 架构与契约参考](docs/architecture_v2.0.md) |
| 完整文档中心与 v1.0 里程碑档案 | [文档中心](docs/README.md) |
| 已完成与规划中的能力 | [路线图](ROADMAP.md)、[主题研究路线](roadmap/README.md) |
| 治理、决策与贡献规范 | [治理](GOVERNANCE.md)、[决策机制](DECISION_MAKING.md)、[贡献指南](CONTRIBUTING.md) |
| AI 辅助验证政策与评审门槛 | [AI 政策](AI-POLICY.md)、[评审清单](review/rubrics/README.md) |

## 验证与已完成的 `v1.0` 基准

```bash
uv run python -B -m formalchemlab.contracts.verify_contracts
```

该验证入口检查 `14` 个冻结的 `@1` schema 与 `v1.0.0` 一致，迁移 `195` 条嵌入审计记录与 `8` 份对账后的 fixture，在 `655` 个映射字段上运行 `158` 项负面矩阵检查，确认 `44` 个模块的无环 DAG，构建隔离 wheel（`14 + 11` 个 schema 与固定目录），并执行仓库卫生检查。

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

## 可行性原型范围与许可

FormalChemLab `v2.0.0` 的协议编译器与 `Modules 1–5` 套件是在已声明的物理假设、操作窗口、传感器噪声模型与数据切片范围内验证的可复现可行性原型。它们**不**构成全工况工业安全认证，也永远不能替代物理泄压装置、硬件联锁或现场环境健康与安全（EHS）资质认定。静态编译不驱动任何执行机构，每份证书都如实标明 `lean_status`（`verified`、`failed` 或 `not_run`），不暗示内核覆盖范围。

本项目基于 [Apache License 2.0](LICENSE) 发布。
