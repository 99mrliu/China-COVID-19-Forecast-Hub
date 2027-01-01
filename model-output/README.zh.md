# 模型输出

[English](README.md) | **中文**

本目录存放 **中国传染病预测中心** 的预测提交文件。每个模型一个子目录，内含 CSV 预测文件。

本文是提交要点速查。完整说明、Hub 集成模型与本地校验见 [英文 README](README.md)。

## 如何提交

1. 将预测 CSV 放入对应的 `model-output/<team_abbr>-<model_abbr>/` 子目录。
2. 向本仓库的 `main` 分支提交 **Pull Request**。
3. GitHub Actions 会用 [hubValidations](https://github.com/hubverse-org/hubValidations) 自动校验。
4. 校验通过后，管理员审核并合并。

## 文件命名

```
<reference_date>-<team_abbr>-<model_abbr>.csv
```

- `reference_date`：提交所在监测周的**周一**（周度目标）或**当月 1 日**（登革热月度目标），格式必须为 `YYYY-MM-DD`（不要用 `/`）
- `team_abbr` 与 `model_abbr` 必须与子目录名、元数据中的 `model_id` 一致

一个文件对应一个参考日期，可以同时包含该日期下所有目标的预测行（例如两个周度呼吸道目标；当某月 1 日恰好是周一时，周度与月度目标也可同文件提交）。

**示例：** `2026-08-31-MUST-SEIRS.csv`

## 文件格式

CSV，编码为 **UTF-8 无 BOM**，且**恰好 8 列**（顺序不限），不允许额外列、行尾多余逗号或空数据行。日期一律用 `YYYY-MM-DD`，不要写成 `2026/8/31` 或 `8/31/2026`。

部分电子表格（尤其是 Windows 版 Excel）保存 CSV 时会写入 BOM，表头会变成 `\ufeffreference_date`，导致校验失败。pandas 请使用 `df.to_csv(path, index=False, encoding="utf-8")`，不要用 `utf-8-sig`。

| # | 列名 | 类型 | 说明 |
|---|------|------|------|
| 1 | `reference_date` | 日期 (`YYYY-MM-DD`) | 监测周起始周一（周度目标）或当月 1 日（登革热）；必须与文件名中的日期一致 |
| 2 | `target` | 字符串 | 见下方目标表 |
| 3 | `horizon` | 整数 | `reference_date` 与 `target_end_date` 之间的周数（周度目标）或月数（登革热） |
| 4 | `target_end_date` | 日期 (`YYYY-MM-DD`) | 目标监测周的起始周一（周度目标）或目标月份的 1 日（登革热） |
| 5 | `location` | 字符串 | 目前仅接受 `CN` |
| 6 | `output_type` | 字符串 | 目前仅接受 `quantile` |
| 7 | `output_type_id` | 数值 | 分位数水平（0–1 之间的小数） |
| 8 | `value` | 数值 | 预测值，非负；阳性率目标为**百分点**（0–100，不是 0–1 的比例），登革热为**整数病例数** |

## 预测目标

| 取值 | 频率 | 说明 |
|------|------|------|
| `wk inc covid prop ili` | 周度 | 门急诊 ILI 病例中 SARS-CoV-2 阳性率（百分点） |
| `wk inc flu prop ili` | 周度 | 国家流感中心（CNIC）每周流感监测报告中，全国流感监测网络 ILI 标本的实验室阳性率（全国序列，百分点）。来源：[流感周报](https://ivdc.chinacdc.cn/cnic/zyzx/lgzb/) |
| `mo inc dengue cases` | 月度 | 法定传染病报告的登革热病例数（整数） |

`target_end_date` 必须满足：周度目标为 `reference_date + horizon × 7 天`；登革热为 `reference_date + horizon 个月`（仍为某月 1 日）。

## Horizon

**周度目标**有效值为 **-5 到 6** 的整数（单位：周）。**-1 到 6** 是预测区间；**-5 到 -2** 对应 oracle 回看，可以提交，但不是必须：

| Horizon | 含义 |
|---------|------|
| -1 | Nowcast：参考周的前一周 |
| 0 | Nowcast：参考周本身 |
| 1 | 提前 1 周预测 |
| … | … |
| 6 | 提前 6 周预测 |

**登革热月度目标**有效值为 **-5 到 3** 的整数（单位：月）。**-1 到 3** 是预测区间（-1 为参考月的前一月，0 为参考月本身，1..3 为提前 1–3 个月）；**-5 到 -2** 对应 oracle 回看。

可提交其中任意子集；建议补齐全部 horizon 以便与其他模型可比，但校验并不要求全部 horizon。对文件中**每一个**已提交的 horizon，都必须给出下面全部 23 个分位数。

## 必填分位数（23 个）

每个 `reference_date`、`horizon`、`target`、`location` 组合都需要这 23 个水平：

```
0.01, 0.025, 0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45,
0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95, 0.975, 0.99
```

```python
quantiles = [0.01, 0.025, 0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35,
             0.4, 0.45, 0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8,
             0.85, 0.9, 0.95, 0.975, 0.99]
```

## 常见校验失败原因

| 现象 | 原因 | 处理方法 |
|------|------|----------|
| `[req_vals]` 失败 | 某个已提交 horizon 的分位数不足 23 个 | 文件中每个 horizon 都提供上表全部 23 个水平 |
| 提示缺少 `reference_date` 列 | 文件带 UTF-8 BOM，表头读成 `\ufeffreference_date` | 另存为 UTF-8 无 BOM |
| CSV 日期解析失败 / `CSV conversion error to date32` / 非法值如 `2026/8/31` | 日期写成了斜杠或 Excel 本地格式（`2026/8/31`、`8/31/2026`）而非 ISO | `reference_date`、`target_end_date` 以及文件名中的日期一律用 `YYYY-MM-DD` |
| 出现意外额外列 / 因行尾逗号导致 `file_read` 或 schema 问题 | 末尾空列或空数据行（从电子表格导出时常见） | 恰好 8 列，不要末尾空列或空数据行 |
| `[round_id_valid]` 失败 | `reference_date` 不是周一（周度目标）或不是某月 1 日（登革热），或该轮次尚未开放 | 周度目标使用监测周起始周一，登革热使用当月 1 日；轮次随目标数据更新而开放 |
| `[valid_vals]` 失败 | 负值、把阳性率写成了 0–1 的比例，或登革热病例数带小数 | 阳性率使用 0–100 刻度的非负百分点，登革热使用非负整数 |

## 更多说明

集成模型（`CNCovidHub-ensemble`）、本地校验步骤与提交窗口见 [英文 README](README.md)。周度参考日的窗口是上周五 00:00 至本周三 23:59（北京时间）；周四提交不会通过校验。登革热在每月 1 日不是周一时，窗口是 1 日前 14 天至当月 4 日 23:59。例如参考日 2026-12-01 从 2026-11-17 开到 2026-12-04。1 日是周一时仍用周度窗口，下一次是 2026-06-01。

## 支持

- **技术问题**：[GitHub Issues](https://github.com/dailypartita/China-Infectious-Disease-Forecast-Hub/issues)
- **一般咨询：** yang_kaixin@gzlab.ac.cn
- **Dashboard：** [China Infectious Disease Forecast Dashboard](https://dailypartita.github.io/China-Infectious-Disease-Forecast-Dashboard/)
