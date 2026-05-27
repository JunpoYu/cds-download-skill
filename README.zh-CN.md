# CDS Download Skill

[English README](README.md)

这是一个用于 Codex 的 skill，帮助用户以更规范、稳健的方式从 Copernicus Climate
Data Store (CDS) 下载数据。

这个 skill 优先覆盖 ERA5 和 ERA5-Land，同时也支持其他 CDS 数据集。对于非 ERA5
数据集，它会要求以数据集页面中的官方 "Show API request code" 作为请求字段和取值的依据。

## 它能做什么

- 帮助选择 `cdsapi` 或 `ecmwf-datastores-client`。
- 在写下载脚本前先设计合理的请求拆分方案。
- 生成支持断点续跑、跳过已完成文件、临时文件写入和失败汇总的 Python 下载流程。
- 诊断常见 CDS 错误，例如未接受 Terms of Use、请求过大、字段无效、认证失败、超时、
  NetCDF 转换失败等。
- 避免把 API key 写入脚本。
- 对真实下载进行初始监控：直到第一次进度出现，或最多等待 5 分钟；若速度低于
  `100 KB/s`，会提示用户。
- 使用 `ecmwf-datastores-client` 时保存并复用 request id，避免网络波动后重复提交同一请求。

## 安装

把 skill 文件夹复制到 Codex 的 skills 目录：

```bash
mkdir -p ~/.codex/skills
cp -R download-cds-data ~/.codex/skills/download-cds-data
```

安装后重启 Codex，让 Codex 重新发现这个 skill。

## 使用

显式触发：

```text
Use $download-cds-data to write an ERA5 monthly download script for 2m temperature.
```

中文示例：

```text
使用 $download-cds-data，帮我下载 ERA5 2020-2023 年的 2m temperature，按月拆分并支持断点续跑。
```

Codex 加载这个 skill 后，也可以通过 CDS 相关自然语言请求隐式触发，例如：

```text
帮我写一个 ERA5 按月下载 2m temperature 的 cdsapi 脚本。
```

## 内容结构

```text
download-cds-data/
├── SKILL.md
├── agents/openai.yaml
├── assets/
├── references/
└── scripts/
```

主要脚本：

- `scripts/cds_doctor.py`：检查 Python、依赖包、凭据文件、输出目录和磁盘空间。
- `scripts/build_manifest.py`：从请求规格生成 JSONL 下载 manifest。
- `scripts/cdsapi_download_template.py`：基于 manifest 的稳健 `cdsapi` 下载模板。
- `scripts/datastores_download_template.py`：支持 request id 恢复的
  `ecmwf-datastores-client` 下载模板。
- `scripts/diagnose_cds_error.py`：识别常见 CDS 错误日志并给出处理建议。

## 关键行为约束

- 信息不完整时，不生成最终可执行下载脚本；必须先追问 dataset、变量、时间、区域、格式等必要字段。
- 不凭空发明 CDS request key；字段不确定时要求用户提供数据集页面的官方 API 请求片段。
- 大型 ERA5 下载默认倾向 GRIB 和按月拆分，以减少请求过大和服务端 NetCDF 转换失败。
- 真实下载启动后需要监控首次进度，最多等待 5 分钟。
- 非关键 warning 默认降噪，认证、Terms of Use、请求过大、无效字段、无数据、磁盘空间、
  低速下载等关键 warning 必须保留。

## 注意

- 这个 skill 不保存 API key。
- 用户必须在 CDS 数据集页面手动接受对应数据集的 Terms of Use，API 下载才能成功。
- 若强需求是避免网络波动导致重复提交请求，推荐使用
  `ecmwf-datastores-client` 的异步 request id 工作流。
