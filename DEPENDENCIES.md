# 依赖说明

## Python

**3.9 以上，只用标准库。** 无需 pip install 即可运行：

```bash
python tools/build_baseline.py corpus/ data/baseline.json
python tools/build_style_model.py corpus/ data/
python tools/polish.py source/ drafts/
python tools/check_style.py source/ drafts/
python tools/style_distance.py source/ drafts/ polished/
python -m unittest discover -s tests -v
```

## 生成与核验电子书

`python -m pip install -r requirements.txt` 安装 ReportLab（PDF）、Pillow（EPUB 封面）和 PyMuPDF（成品回读）。构建使用 Windows 系统宋体、黑体、隶书、楷体。两种脚本均接受 `--version`，默认使用 `tools/edition.py` 中的候选号。`python tools/verify_edition.py V0.5-rc4` 核对两个文件及冻结稿并生成 `.work/v05/V0.5-rc4-proof.png`。

## 旧版抽取：`extract.py`

只有从 PDF 抽取原文那一步需要外部 CLI `workbuddy-pdf`（不在本仓库内提供）：

```bash
workbuddy-pdf guiyou.pdf out.txt --format txt
python tools/extract.py out.txt source/
```

**这一步只做一次，产物已提交在 `source/`。** 想复现抽取才需要它；只想跑统计、润色、验收，不需要。

## 语料前置

`corpus/` 下的 79 个回次文件由 `tools/split_chapters.py` 从校注本 epub 生成：

```bash
python tools/split_chapters.py "红楼梦.epub" corpus/
```

**`corpus/` 已提交**，正常使用不必重跑。

## 取样与本地原注

不要直接统计整本 EPUB。保留 79 份分回文件作对照；模型清理数字校记并按回号排除 64、67，17、18 合排。主基线 78 回、77 文件、568,488 字符。复算见 `python tools/recheck_style.py` 和 [复核说明](docs/V0.5基线复核.md)。不要把本地语料包上传。

构建前运行 `python tools/blue_notes.py "本地蓝皮.epub"`，按注号配对 20 回 37 条原注，写入 `.work/v05/rc2/blue-notes.json`。缺文件时停止构建，避免悄悄漏注。校样、原注与底稿仅供本地复核。
