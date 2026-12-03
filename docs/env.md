# Seqall 环境检查与依赖安装（env.py）使用文档

## 1. 概述

`seqall/env.py` 模块负责三件与环境相关的事情，对应三条命令：

| 命令 | 作用 | 对应函数 |
| --- | --- | --- |
| `seqall env` | 检查当前环境并列出依赖状态 | `check_env()` |
| `seqall env --install` | 尝试自动安装缺失的依赖 | `install_env()` |
| `seqall check --kind <genome|sra|meta>` | 下载前预检（磁盘/并发/模块/网络） | `preflight()` |

此外，**每次执行 `genome` / `sra` 下载前，程序会自动调用 `preflight()` 进行预检**，
预检不通过（如磁盘不足、网络不可达、必需模块缺失）会直接中止下载并给出明确错误，避免无谓的等待与失败。

---

## 2. 依赖说明

Seqall 的核心代码仅使用 Python 标准库，因此**无需任何第三方 Python 包**即可运行
（ENA / NCBI HTTPS 直连通道可用）。只有在使用下列“可选渠道”时才需要对应的外部工具：

| 工具 | 是否必需 | 用途 |
| --- | --- | --- |
| `curl` | 推荐（强烈建议） | 高速、可断点续传的 HTTP 下载 |
| `datasets` | 可选 | 基因组下载的 `datasets` 渠道（NCBI 官方工具） |
| `prefetch` / `fasterq-dump` | 可选 | SRA 下载的 `sra-tools` 渠道 |
| `ascp` | 可选 | Aspera 高速传输（本版预留） |

---

## 3. `seqall env` —— 检查依赖

直接运行即可打印平台、Python 版本以及每个依赖的检测结果：

```bash
seqall env
```

示例输出：

```
Platform: linux, Python: 3.10.0
Dependency status:
  [OK         ] datasets       -> /opt/conda/bin/datasets
  [OK         ] prefetch       -> /opt/conda/bin/prefetch
  [OK         ] fasterq-dump   -> /opt/conda/bin/fasterq-dump
  [OK         ] curl           -> /usr/bin/curl
  [missing-opt] ascp           ->

Environment looks good.
```

必填依赖缺失会提示 `MISSING-REQ`；可选依赖缺失只提示 `missing-opt`（对应渠道会被自动禁用，不影响其他通道）。

---

## 4. `seqall env --install` —— 自动安装

当检测到缺失的**必需**依赖时，可一键尝试安装：

```bash
seqall env --install
```

安装策略按可用环境自动选择，优先级为：

1. **conda / mamba**（推荐）：`conda install -y -c bioconda ncbi-datasets-cli sra-tools`
2. **Linux + apt**：`sudo apt-get install sra-toolkit curl`
3. **Windows + winget**：`winget install curl`
4. 以上均不可用：打印手动安装指引

安装完成后，再次运行 `seqall env` 验证结果。

> 说明：脚本只负责“检测缺失并调用最合适的包管理器”，不会强制覆盖已有环境；
> 若你使用 conda，最稳妥的方式是在独立环境中安装：
> `conda create -n seqall -c bioconda -c conda-forge python=3.10 ncbi-datasets-cli sra-tools`

---

## 5. 下载前预检 `seqall check`（preflight）

预检会在每次下载前自动执行；你也可以单独运行它来做“干跑”检查：

```bash
seqall check --kind genome -o out
seqall check --kind sra   --estimate 20G -o out
seqall check --kind meta  -o out
```

### 5.1 预检检查项

| 检查项 | 说明 | 失败级别 |
| --- | --- | --- |
| 输出目录可写 | 创建输出目录并写入测试文件 | 失败（中止） |
| 必需 Python 模块 | 检查 `urllib`/`json`/`zipfile`/`concurrent.futures`/`threading` 等标准库 | 失败（中止） |
| 多线程并行能力 | 报告 CPU 核数，并做短并发自测，确认本机支持多线程 | 仅警告（不中止） |
| 渠道工具 | 检查所选 kind 对应渠道所需的外部工具；缺失的可选工具只禁用该渠道 | 可选工具：仅警告 |
| 网络连通性 | 检测 NCBI / ENA 是否可达（依据 kind 判断必需项） | 失败（中止） |
| 磁盘空间 | 见 5.2 | 估算不足则失败，否则仅警告 |

### 5.2 磁盘空间检查

- 当能估算总下载量时（例如 SRA 通过 `fastq_bytes` 累加），若剩余空间 `< 估算量 × 1.15`，**硬失败并中止**（避免下载到一半写满磁盘）。
- 无法估算时（如基因组），仅当剩余空间 `< --min-free` 时**警告**（不中止），由用户判断。

相关选项：

```bash
seqall check --kind sra --estimate 20G      # 显式告知预计需要 20G
seqall genome --taxon "E. coli" -o out --min-free 5G   # 剩余 <5G 时警告
```

`--min-free` 支持单位：`B K M G T`（如 `500M`、`2G`），默认 `1G`。

---

## 6. 并行下载（依赖多线程能力）

预检确认本机支持多线程后，可用 `--max-parallel N` (>1) 开启多线程并发下载多个组装 / 多个 run：

```bash
seqall genome --taxon "Escherichia coli" -o ecoli --max-parallel 4
seqall sra --file ids.txt -o reads --max-parallel 4
```

默认 `--max-parallel 1`（串行，最稳妥）。并发下载时每个任务的状态仍会即时写入
`seqall_state.json`，因此**中断后续传逻辑依旧有效**。

---

## 7. 自动安装的实现逻辑

`install_env()` 的判定顺序：

1. 存在 `conda` 或 `mamba` → 用 bioconda 安装必需工具；
2. Linux 且存在 `apt`/`apt-get` → 用 apt 安装（需要 sudo）；
3. Windows 且存在 `winget` → 安装 curl；
4. 都不存在 → 打印手动安装提示并返回失败。

---

## 8. 常见问题

- **`curl` 找不到**：Linux 用 `apt-get install curl`；Windows 10+ 自带 curl，或用 `winget install curl`。
- **`datasets` 渠道下载返回 0 records**：多为客户端版本过旧，建议升级；程序会自动回退到 `ncbi-https` 直连通道，不影响使用。
- **SRA 某些 run 在 ENA 没有 fastq**：程序会自动切换到 `sra-tools` 或 `aws` 渠道重试。
- **预检报磁盘不足**：清理磁盘或调小 `--estimate` / 调大可用空间后重试。
- **并行下载卡住**：把 `--max-parallel` 设回 1 排查是否为站点限速。

---

## 9. 快速示例

```bash
# 1) 安装后先检查
seqall env

# 2) 单独做下载前预检
seqall check --kind genome -o ecoli

# 3) 下载基因组（预检会自动执行）
seqall genome --taxon "Escherichia coli" --level complete -o ecoli

# 4) 下载原始测序数据并开启 4 线程
seqall sra --file ids.txt -o reads --max-parallel 4

# 5) 获取样本元数据
seqall meta --id PRJNA987654 -o meta --format csv
```

更多说明见项目根目录 `README.md`。