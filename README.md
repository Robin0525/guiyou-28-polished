# 癸酉本《石头记》后二十八回 · 行文润色工程

**这个项目只做一件事：用《红楼梦》前八十回的语言，重写癸酉本后二十八回的行文。**

起因很具体。癸酉本的情节骨架有人觉得有意思，但**文字、语言、辞藻明显不如现在通行的前八十回**——句子长、腔调生、词汇杂、人物说话一个味。所以这里不是校勘，不是续写，不是考据，是把同一段情节**用曹雪芹的语言重新说一遍**。

判断标准只有三条，顺序不能颠倒：

1. **辞藻**——用词是不是那个时代的词（不是"死翘翘""老乡""一会儿"）
2. **句法**——句子是不是那个骨架（「便」「一面…一面」「一语未了」撑起来的）
3. **腔调**——是不是那个人在说话（宝玉的痴、黛玉的尖、宝钗的稳、凤姐的利）

三条里，**辞藻最容易改，腔调最难**。全部可执行规则在 `docs/行文规则手册.md`。

本项目**不是**校勘本、不是学术整理本，是一次**语言层的改写实验**。润色稿是**现代人写的仿作**，不是文物，不是"还原"。

## 电子书发布状态

V0.5-rc14 是基于 2017 年蓝皮典藏版制作的本地校样。取得版权方对电子书网络发行的授权前，项目暂停公开分发电子书。GitHub Releases 中此前上传的电子书附件已撤下，仓库保留按回拆分的 Markdown 源码、构建工具和编校记录，公开更新不附 PDF、EPUB 或整书合订稿。

第 81–108 回已完成逐回通读。20 回中的 37 条蓝皮原注已恢复双向链接，可从正文定位词跳至原注，再由注首序号返回。[编校记录](docs/V0.5-P1全文通读.md) · [更新日志](CHANGELOG.md)

## 先读这个

**`docs/行文规则手册.md`** —— 全部蒸馏结果压缩成 30 条可执行规则 + 禁区清单 + 操作顺序。润色癸酉本按它执行，不必读笔记。

| 文件 | 是什么 |
|---|---|
| `docs/行文规则手册.md` | **施工图**：30 条规则、8 处叙述者显身、禁区清单、作废教训 |
| `docs/换底本_蓝皮2017_迁移计划.md` | 换底本记录：分级、逐回要点、体例约定（硬规则） |
| `docs/ch081重做对比.md` | 旧底本 v1 vs v2 逐项对照（历史资料） |
| `docs/精读/` | 第 1—46 回逐回笔记（过程物，查原句用） |
| `polished/` | **主版本**：28 回精修稿（当前按蓝皮 2017 底本） |
| `archive/` | 旧稿留档（旧底本时期） |
| `data/` | 全量统计与基线，可复算 |
| `CHANGELOG.md` | 从立项到当前的全部改动记录 |

## 工程

```bash
python -m unittest discover -s tests -v      # 回归测试：口径 / 保护 / 指标
python tools/verify_protected.py             # 回目/诗/批语逐字核验
python tools/check_style.py source drafts polished --out docs/验收报告.md
python tools/style_distance.py source drafts polished --out docs/风格距离.md
python tools/polish.py source drafts         # 重新生成规则初稿
```

- 核心脚本（统计、核验、规则润色）**只依赖 Python 标准库**；构建 PDF/EPUB 才需 reportlab / Pillow（详见 `DEPENDENCIES.md`）
- 基线：从指定校注本 EPUB 分回；第十七、十八回合排。去除数字校记号和整行校记，第六十四、六十七回不参加任何主模型统计。78 回、77 个文件，含标点共 **568,488 字符**。CI 核对主基线字符数。[复核记录与对照组](docs/V0.5基线复核.md)。

**测试守三件事**：两个 json 字数一致、诗词批语一字不动、精修稿指标不退步。

## 底本来源

`source/` 下的正文，取自：

> **《癸酉本石头记后28回》**（2017 年当代世界出版社 典藏版）
> 编：金俊俊、何玄鹤

蓝皮本为正式出版物（ISBN 9787509012086 系 2017 年当代世界出版社版一系），底本相对 2011 年三周年网络第六版改订了若干回目与情节（如删去「元春凌迟现场」、改写巧姐被救线等）。原书自称清代抄本，学界不采信；本项目仅按原样收录作为语言研究对象，不对其权利归属作任何主张。详见 [NOTICE.md](NOTICE.md)。

## 许可

代码沿用 PolyForm Noncommercial 1.0.0，文本许可仅及项目有权授权的原创部分。[LICENSE](LICENSE) 不授权转载整书、底本、第三方校注或语料；[版权说明](NOTICE.md) 列有发布前核查项。

## 项目规则

**只动文风，不动情节**：

1. **回目不改**。底本回目原样保留（含仍存疑的「昵近」「千翼方」「乘游槎」「孤倔」「淡后事」等）。
2. **诗词不改**。回前诗、联句、曲词、引诗原样保留，残缺亦照录为 `□`。
3. **批语不改**。批语、校记统一使用 `【】`，三处墨污按语紧跟原缺字方框随文排印，其余另段。
4. **不增不删情节**。底本有的一句不少、底本无的一句不加，不杜撰原文没有的字句。
5. **只动行文**。叙述、对白、连接词、语气词、句长；明显同音形近误植可改（见勘误说明）。

以上规则不是口头承诺，是可复现的核验：

- [保护文本核验](docs/诗词批语回目核验.md)：28 回、33 个正文引文块、81 条批校、28 个缺字方框，另验情榜、考语和附录。
- **[docs/勘误与保留说明.md](docs/勘误与保留说明.md)** —— 底本仍存疑的文字、残缺诗、脱漏处逐条列出，说明哪些按规则保留、哪些在正文里改正。

核验命令：`python tools/verify_protected.py`（有缺失即退出码 1，已接入测试）。

## 底层逻辑：五层风格模型

润色依据不是"读得多所以有语感"，而是一份从校注本前八十回算出来的统计模型，见 **[docs/STYLE_MODEL.md](docs/STYLE_MODEL.md)**。

| 层 | 内容 | 产物 |
|---|---|---|
| L1 | 36 个功能词密度 | `style_model.json` |
| L2 | 29 个套语与句式框架 | `patterns.tsv` |
| L3 | 18 种引语动词分布 | `dialogue_tags.tsv` |
| L4 | 句长均值与五档分布 | `style_model.json` |
| L5 | 对白占比、45 人物声口档案 | `char_profiles.tsv` |

模型测出四件肉眼看不出的差异（以换底本前初稿为例）：

- **「被」超用约 6.9 倍**（蓝皮原稿 19.20 vs 基线 2.78，每万字）
- **「把」超用约 2–3 倍**（29.29 vs 11.9）
- **裸「道」偏多、「笑道」偏少**
- **>40 字长句占比约翻倍**（约 22% vs 11%）

同时测出对白占比：正文口径 **46.0% vs 39.4%**，癸酉本对白偏少。

> 口径更正：初版把校注本的注释（占 19.1%）也算进正文，得出"对白占比几乎一致"的错误结论。剔除注释后已推翻，详见 `docs/STYLE_MODEL.md` 顶部。

定性层的蒸馏结果见 **[docs/文风档案·红楼梦前80回.md](docs/文风档案·红楼梦前80回.md)**（用 `book-style-distill` skill 产出，16 维逐条附原文例句）。

## 目录

```
source/     底本：蓝皮2017，28 回 + appendix.md（前八十回批语摘录），未改动
drafts/     规则初稿：28/28 回，词汇与语气词层（由蓝皮 source 重新生成）
polished/   人工精修稿：28/28 回 + appendix.md + appendix2.md（勘误与保留说明）
data/       baseline.json  lexicon.tsv  style_model.json  patterns.tsv
            dialogue_tags.tsv  char_profiles.tsv  changes.json
tools/      extract  extract_blue_2017  build_baseline  build_style_model
            polish  check_style  style_distance  corpus  verify_protected
            build_pdf  build_epub
docs/       STYLE_MODEL 文风档案·红楼梦前80回 STYLE_GUIDE METHOD
            验收报告 风格距离 诗词批语回目核验 勘误与保留说明 换底本迁移计划
```

## 用法

```bash
# 1. 换底本时重新抽取（仅作记录；source/ 已有蓝皮稿）
python tools/extract_blue_2017.py <蓝皮.epub> source/

# 2. 建基线（词汇层）与风格模型（五层）——基线仍用校注本 corpus/
python tools/build_baseline.py    corpus/ data/baseline.json
python tools/build_style_model.py corpus/ data/

# 3. 规则润色
python tools/polish.py source drafts

# 4. 验收
python tools/check_style.py    source drafts polished --out docs/验收报告.md
python tools/style_distance.py source drafts polished --out docs/风格距离.md
```

文本分析使用标准库。电子书构建与核验见 [依赖说明](DEPENDENCIES.md)。

## 语言指标（前次全书统计）

| 指标 | 前八十回选样 | 蓝皮原稿 | 精修稿 |
|---|---:|---:|---:|
| 平均句长 | 23.51 | 29.87 | 约 23.9 |
| 便 / 万字符 | 44.72 | 14.96 | 44.19 |
| 一面……一面 / 万字符 | 4.20 | 0.09 | 3.56 |
| 被 / 万字符 | 2.78 | 19.20 | 7.56 |

[基线复核](docs/V0.5基线复核.md) · [语言验收](docs/验收报告.md) · [风格距离](docs/风格距离.md)。配对指标是正则近似，人物语气与被动句需看上下文。

## 构建与发布

```bash
python -m pip install -r requirements.txt
python -X utf8 -m unittest discover -s tests -v
python tools/blue_notes.py "本地蓝皮.epub"  # 生成仅供本地校样使用的原注层
python tools/build_pdf.py --version V0.5-rc14
python tools/build_epub.py --version V0.5-rc14
python tools/verify_edition.py V0.5-rc14
python tools/verify_reflow.py V0.5-rc14
```

正式版本号为 `V0.X.YYYYMMDD`，最后八位取实际发布日期，两种格式和核验脚本使用同一编号。历史标签不改。

排版约定：正文宋体，回前诗云、独立诗词和已识别的行内引诗用楷体，回目隶书，批语楷体着朱；标点避头尾（行首不放收尾标点，行尾不放起首标点）。

附录两种，均不计入第百零八回：

- **附录一　前八十回批语摘录**（蓝皮原书附录，按全文核对）
- **附录二　勘误与保留说明**（读者版；工程版另见 [docs/勘误与保留说明.md](docs/勘误与保留说明.md)）

## 进度

见 [progress.md](progress.md) 与 [CHANGELOG.md](CHANGELOG.md)。规则初稿 28/28 回；人工逐回精修 28/28 回（第八十一至一百零八回，蓝皮底本），逐回字数、句长、便与一面的密度、段长、感叹号密度均记录在案。[全文连续通读](docs/V0.5-P1全文通读.md)已完成第 81–108 回（28/28），七批共 431 条修订。PDF 共 405 页，EPUB 已通过四组模拟重排，跨阅读器真机验收待做。电子书网络发行授权仍待取得。

## 免责

本项目不是考证、不是校勘、不是新版本。任何以本项目产出作为"红学证据"或"曹雪芹原文"的引用，均属误用。详见 [NOTICE.md](NOTICE.md)。
