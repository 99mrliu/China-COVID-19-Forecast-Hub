<div align="center">

# 中国传染病预测中心 Forecast Hub

[English](README.md) | **中文**

</div>

基于 [Hubverse](https://hubverse.io/) 框架构建的协作式预测中心，用于收集、校验和归档三类概率预测：中国疾控中心哨点监测中门急诊 ILI 病例的 SARS-CoV-2 阳性率、国家流感中心（CNIC）每周流感监测报告中全国流感监测网络 ILI 标本的实验室阳性率，以及全国法定传染病报告中的登革热月度病例数。

**在线 Dashboard：** [dailypartita.github.io/China-Infectious-Disease-Forecast-Dashboard](https://dailypartita.github.io/China-Infectious-Disease-Forecast-Dashboard/)

**目标数据：** [cn_cdc_dashboard](https://github.com/dailypartita/cn_cdc_dashboard) · **已观测覆盖：** 见 `target-data/time-series.csv`（由定时同步每周更新）· **已配置提交轮次：** 周度周一自 2009-09-07 至 2027-10-25；登革热月度自 2024-01-01 至 2027-10-01

## 平台功能

### 预测目标

轮次 ID 都是 `reference_date`。周度目标和一个登革热任务放在第 0 轮，日期只有周一。不是周一的登革热每月 1 日放在第 1 轮，提交窗口更长。

**周度呼吸道目标**

- **指标：**
  - `wk inc covid prop ili` — 中国疾控中心《全国急性呼吸道传染病哨点监测情况》中，门急诊 ILI 病例的 SARS-CoV-2 核酸阳性率（周度）
  - `wk inc flu prop ili` — 国家流感中心（CNIC）每周流感监测报告中，全国流感监测网络 ILI 标本的实验室阳性率（全国序列，周度）。来源：[流感周报](https://ivdc.chinacdc.cn/cnic/zyzx/lgzb/)
- **地区：** `CN`（全国）
- **输出：** 23 分位数概率预测（horizon -5 至 6 周，其中 -1 至 6 为预测区间；reference_date 为 2009-09-07 起的周一。可提交其中任意子集。建议补齐 -1 至 6 以便可比，但校验并不要求全部）
- **单位：** 百分点（如 `13.5` 表示 13.5%），非比例值

**登革热月度目标**

- **指标：** `mo inc dengue cases` — 法定传染病报告的登革热月度病例数
- **地区：** `CN`（全国）
- **输出：** 23 分位数概率预测（horizon -5 至 3 个月，其中 -1 至 3 为预测区间；reference_date 为 2024-01-01 起的每月 1 日）
- **单位：** 病例数（整数）

### 预测提交

- 在 `model-metadata/` 注册模型元数据
- 通过 Pull Request 向 `model-output/` 提交周度预测 CSV
- 文件命名：`<reference_date>-<team_abbr>-<model_abbr>.csv`

### 自动校验

所有 Pull Request 通过 [GitHub Actions](.github/workflows/validate-submission.yaml) 调用 [hubValidations](https://github.com/hubverse-org/hubValidations) 自动校验。

## 参与模型

| 团队 | 模型 |
|------|------|
| GZNL | NextWave（新冠阳性率周期演变 / 下一波情景预测）、VincentAvg |
| XMU_CTModelling | FNN, LSTM, XGBoost, GRU, TCN |
| MUST | SEIRS |

最新排名与详细指标请查看 Dashboard [Evaluation 页面](https://dailypartita.github.io/China-Infectious-Disease-Forecast-Dashboard/eval.html)。

## 数据更新

| 环节 | 时间 |
|------|------|
| CDC 哨点监测报告发布（新冠） | 每周（通常周三） |
| 国家流感中心流感周报 | 每周 |
| 目标数据同步 | 通过 `target-data/update_from_cncdc.py` 从 [cn_cdc_dashboard](https://github.com/dailypartita/cn_cdc_dashboard) 更新（已自动化：`sync-target-data.yaml`） |
| 周度预测提交截止 | 每周三 23:59（北京时间） |
| 登革热预测提交截止 | 参考月 4 日 23:59（北京时间）。窗口在 1 日的前 14 天打开。1 日恰好是周一时，用周度截止。 |
| Dashboard 数据更新 | 每周四 17:33 UTC（自动） |

监测数据来源：新冠来自中国疾控中心[《全国急性呼吸道传染病哨点监测情况》](https://www.chinacdc.cn/jksj/jksj04_14275/)（门急诊 ILI 核酸阳性率），流感来自[国家流感中心每周流感监测报告](https://ivdc.chinacdc.cn/cnic/zyzx/lgzb/)（全国流感监测网络 ILI 标本实验室阳性率），登革热来自中国疾控中心[《法定传染病疫情概况》](https://www.chinacdc.cn/jksj/jksj01/)。结构化数据库：[cn_cdc_dashboard](https://github.com/dailypartita/cn_cdc_dashboard)。

## 仓库结构

```
China-Infectious-Disease-Forecast-Hub/
├── hub-config/          # Hub 配置（admin、tasks、schema）
├── model-metadata/      # 模型注册（每个模型一个 YAML）
├── model-output/        # 预测提交（每个模型一个目录）
├── ensemble/            # Hub 集成模型的权重与生成脚本
├── target-data/         # 观测真值与 oracle 数据
│   ├── time-series.csv
│   ├── oracle-output.csv
│   └── update_from_cncdc.py
└── .github/workflows/   # PR 自动校验 + target-data 同步
```

## 技术架构

| 组件 | 说明 |
|------|------|
| 框架 | [Hubverse](https://hubverse.io/) |
| Schema | Hubverse v6.0.0 |
| 校验 | hubValidations + GitHub Actions |
| 目标数据 | [cn_cdc_dashboard](https://github.com/dailypartita/cn_cdc_dashboard) |
| Dashboard | [中国传染病预测中心 Dashboard](https://dailypartita.github.io/China-Infectious-Disease-Forecast-Dashboard/) |

### 配置文件

- [`hub-config/admin.json`](hub-config/admin.json) — Hub 基本设置
- [`hub-config/tasks.json`](hub-config/tasks.json) — 建模任务与分位数要求
- [`hub-config/target-data.json`](hub-config/target-data.json) — 目标数据标准配置
- [`hub-config/model-metadata-schema.json`](hub-config/model-metadata-schema.json) — 元数据 schema

### 自动化工作流

- **Hub Submission Validation (R)**（`validate-submission.yaml`）— 使用官方 [hubverse-actions](https://github.com/hubverse-org/hubverse-actions) 校验预测与元数据 PR，结果由 `validate-submission-comment.yaml` 回帖到 PR
- **Hub Config Validation (R)**（`validate-config.yaml`）— 按 hubverse schema 校验 `hub-config/` 变更
- **Hub Target Data Validation (R)**（`validate-target-data.yaml`）— 校验 PR 中的 `target-data/` 变更
- **Sync target data from cn_cdc_dashboard**（`sync-target-data.yaml`）— 定时/手动从 cn_cdc_dashboard 刷新 `target-data/` 与 `tasks.json` 日期；提交前先过结构化校验门槛，无变更不提交

## 参与贡献

### 注册模型

1. 在 [`model-metadata/`](model-metadata/) 创建 YAML 元数据文件
2. 按 [模型元数据指南](model-metadata/README.md) 提交 Pull Request

### 提交预测

1. 将 CSV 文件放入 `model-output/<team_abbr>-<model_abbr>/`
2. 按 [模型输出指南（中文）](model-output/README.zh.md) 填写格式与分位数要求（完整英文说明：[English](model-output/README.md)）
3. 在提交窗口内合并 Pull Request。周度参考日（周一）的窗口是**上周五 00:00 至本周三 23:59**（北京时间）。周四及以后会被校验拒绝，因为上一监测周的观测通常已在周四公布。登革热参考日是每月 1 日；这一天不是周一时，窗口是**1 日前 14 天 00:00 至当月 4 日 23:59**。法定传染病月报最早在次月 5 日公布，所以 4 日截止时上月病例还不是官方数字。1 日恰好是周一时，这一天仍用周度窗口。
4. 校验前请将 PR 分支与 `main` 最新代码同步

### 更新目标数据

已由 GitHub Actions 定时执行（周五/周日 08:00 UTC），也可在 Actions 里手动跑 **Sync target data from cn_cdc_dashboard**。本地手动：

```bash
python3 target-data/update_from_cncdc.py --from-github
```

该脚本从 [cn_cdc_dashboard](https://github.com/dailypartita/cn_cdc_dashboard) 最新数据刷新 `time-series.csv`、`oracle-output.csv` 和 `hub-config/tasks.json`。

## 数据获取

| 数据集 | 路径 | 说明 |
|--------|------|------|
| 目标时间序列 | `target-data/time-series.csv` | 周度观测阳性率 + 登革热月度病例数 |
| Oracle 输出 | `target-data/oracle-output.csv` | 评估与 Dashboard 用真值 |
| 模型预测 | `model-output/<model_id>/` | 已提交的概率预测 |
| Hub 配置 | `hub-config/` | 任务定义与管理配置 |

也可通过 [Dashboard 数据页面](https://dailypartita.github.io/China-Infectious-Disease-Forecast-Dashboard/data.html) 交互式浏览。

## 相关链接

- [Forecast Dashboard](https://dailypartita.github.io/China-Infectious-Disease-Forecast-Dashboard/)
- [cn_cdc_dashboard](https://github.com/dailypartita/cn_cdc_dashboard)
- [Hub Issues](https://github.com/dailypartita/China-Infectious-Disease-Forecast-Hub/issues)
- [Hubverse 文档](https://docs.hubverse.io/)

## 联系方式

- **技术问题：** [GitHub Issues](https://github.com/dailypartita/China-Infectious-Disease-Forecast-Hub/issues)
- **一般咨询：** yang_kaixin@gzlab.ac.cn

## 许可证

详见 [LICENSE](LICENSE) 文件。
