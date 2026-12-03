# Seqall 可视化控制台（Java GUI）

一个基于 **Java Swing** 的图形界面，封装了 Python 命令行工具 `seqall`，
可在 **Windows** 与 **Ubuntu / Linux** 上通过鼠标点击完成 NCBI 数据下载。
界面采用深色科技风（深蓝底 + 青色高亮 + 圆角发光按钮）。

## 功能

- 环境检查与依赖安装（`seqall env` / `seqall env --install`）
- 基因组下载（物种/属/分类号、组装水平、格式、RefSeq 过滤、渠道、并行数）
- 原始测序数据下载（BioSample/BioProject/run，支持单 ID 或列表文件，fastq.gz）
- 样本元数据获取（json / csv / text）
- 下载前预检（磁盘空间、多线程能力、必需模块、网络、渠道工具）
- 实时运行日志、停止按钮、完成后的工作报告弹窗
- 设置：可配置启动命令（seqall / python3 -m seqall）与默认输出目录，自动保存

## 前置条件

1. **Java 运行环境 JRE 11+**（Swing 随 JRE 提供，无需额外库）。
2. **Python 3.7+** 并已安装 `seqall`：

   ```bash
   pip install -e /path/to/Seqall     # 或 pip install seqall
   seqall env                        # 验证可用
   ```

GUI 启动时会自动检测启动命令（依次尝试 `seqall`、`python3 -m seqall`、`python -m seqall`），
也可在“设置”页手动指定。

## 编译与运行

### Linux / Ubuntu

```bash
cd gui
./build.sh      # 编译到 out/
./run.sh        # 启动界面
```

### Windows

```bat
cd gui
build.bat       # 编译
run.bat         # 启动界面
```

> 说明：程序使用纯标准库 Swing，跨平台一致；对话框、文件选择器等均为系统原生外观。

## 使用要点

- 左侧选择功能页（环境检查 / 基因组下载 / 原始数据 SRA / 样本元数据 / 设置 / 关于）。
- 每个下载页底部有“开始下载”与“仅环境预检”两个按钮；预检不通过会直接在日志中报错。
- 底部“运行日志”实时显示命令行输出；运行中可点“停止”终止当前任务。
- 任务完成后若生成报告，会弹出“运行报告”（计划/成功/失败/跳过/总数据量）。
- 输出目录默认位于用户主目录下的 `seqall_output`，可在设置中修改。

## 目录结构

```
gui/
  src/seqall/ui/   Java 源码
  build.sh / build.bat   编译脚本
  run.sh / run.bat       运行脚本
  out/                   编译输出（class 文件）
```