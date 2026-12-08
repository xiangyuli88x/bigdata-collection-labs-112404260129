# 实验三：QQ邮箱10封邮件与正文采集

本次实验使用 Playwright 操作可视浏览器，由本人扫码登录，采集10封邮件的基础字段与正文，使用 pandas 保存并回读 CSV。

姓名：李翔宇　学号：112404260129　班级：数据1241　实验日期：2026-12-08。

## 文件导航

| 文件 | 内容 |
|---|---|
| [REPORT.md](REPORT.md) | 实验报告、实际结果、问题分析及复现步骤 |
| [qq.py](qq.py) | 本次10封邮件采集程序 |
| [export_public.py](export_public.py) | 回读原始CSV、生成脱敏副本与核验记录 |
| [data/basic_10_public.csv](data/basic_10_public.csv) | 基础结果脱敏副本，10行×5列 |
| [data/details_10_with_body_public.csv](data/details_10_with_body_public.csv) | 正文结果脱敏副本，10行×8列 |
| [evidence/verification_20261208.json](evidence/verification_20261208.json) | 字段对应、正文长度、状态、原始文件哈希等核验结果 |

## 运行

先启动 Docker Desktop 和课程 `L07_L08_Playwright_Visual_Addon/start-course-visual.bat`，再在 JupyterLab Terminal 中执行：

```bash
cd /home/pwuser/workspace/bigdata-collection-labs-112404260129/lab03
python qq.py
```

本人在可视浏览器中扫描二维码并确认登录。程序会在 **qq.py 所在目录** 写入 `basic_10.csv` 与 `details_10_with_body.csv`。旧文件被 Excel 等程序占用时，会另存带随机后缀的文件，并在终端给出实际路径。

采集完成后，在同一目录运行：

```bash
python export_public.py
```

该命令只读取本地CSV，不登录邮箱、不重新采集。脱敏数据保留行数、列结构、对应关系、列表时间和正文长度；真实邮件ID、发件人、邮箱、主题及正文被替换为代号或长度说明。它们不是原始邮件的全文公开副本。

## 本次结果与范围

核验得到10个唯一邮件ID，两份CSV的5个基础字段逐项对应，发件人邮箱无缺失；10封正文状态均为“成功”，全部有文字，读取失败0封。

附件列为预留字段，当前脚本没有下载附件。本次提交只记录10封基础信息与正文采集，不包含全邮箱、固定三批采集或数据库入库。

原始CSV、包含私人字段的运行截图与日志、浏览器认证信息只保留本地，未作为公开实验数据提交。
