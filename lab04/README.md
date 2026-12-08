# 实验四：Scrapy古诗词采集

采集教材网站前10首唐诗，依次完成列表解析、CSV导出、详情正文提取和MySQL入库。工程使用课程Docker环境，最终结果见[实验报告](实验报告-Scrapy版.md)和[实验核对Notebook](实验核对.ipynb)。实验依据教师提供的Scrapy版资料完成，原始教学资料仅在本地保留，不随学生成果上传。

2026-12-08本轮实际运行结果：CSV为10条，两份JSON各10条；MySQL从10条增加至20条，本轮新增10条，三个业务字段与本轮JSON完全一致。入库前真实基线记录于北京时间15:23:02，条数10、最大id为10；三首详情网页抽查通过，四阶段最终日志均无ERROR，Notebook已保存7个代码单元的真实执行输出。本轮第四阶段2次502已由Scrapy重试成功。

首次成功入库曾由0条增加至10条；随后在Jupyter Terminal重跑脚本，保留原有记录并重新记录基线，形成当前10条增加至20条的结果。报告中的本轮计数及数据库截图以此次重跑为准，额外的SELECT查询与结果核对没有新增数据库记录。

## 运行方法

启动课程已有的 `start-course.bat` 和 `start-mysql.bat`，在JupyterLab新建Terminal，运行：

```bash
cd /home/pwuser/workspace/bigdata-collection-labs-112404260129/lab04
python run_lab.py
```

脚本通过独立Scrapy进程执行四阶段，并分段执行Notebook核对。成功后会保存CSV、两份JSON、阶段日志和带真实输出的Notebook；任一阶段缺少10条或核对失败都会停止。

本机已经配置数据库密码。复制工程到新环境时，将 `shici/.env.example` 复制为 `shici/.env`，填写教师分配的 `SHICI_MYSQL_PASSWORD`；`.env` 已忽略，不上传仓库。MySQL连接使用课程服务名 `mysql`、教学账号 `student`、数据库 `smartpark_lab`，不使用Windows本机的localhost。

**每次完整运行会向 `tangshi` 表新增10条。** 脚本不会清表，也不会跨运行去重；它会在本轮入库前记录真实基线，再检查本轮新增数量和字段。`-O` 只覆盖输出文件。仅查看现有结果时，直接打开Notebook并运行全部单元即可，默认读取已保存的入库前基线，不重复启动爬虫。

## 分阶段操作

在以下目录运行Scrapy命令：

```bash
cd /home/pwuser/workspace/bigdata-collection-labs-112404260129/lab04/shici
```

```bash
# 第一阶段：打印10组名称和作者，不导出Item、不连接MySQL。
scrapy crawl tangshi -a phase=1 -s 'ITEM_PIPELINES={}' -s LOG_FILE=logs/phase1.log

# 第二阶段：仅列表字段，CSV使用utf-8-sig。
scrapy crawl tangshi -a phase=2 -s 'ITEM_PIPELINES={}' -O data/tangshi_list.csv -s FEED_EXPORT_FIELDS=name,author -s FEED_EXPORT_ENCODING=utf-8-sig -s LOG_FILE=logs/phase2.log

# 第三阶段：详情正文，JSON保持utf-8。
scrapy crawl tangshi -a phase=3 -s 'ITEM_PIPELINES={}' -O data/tangshi_detail.json -s LOG_FILE=logs/phase3.log

# 第四阶段：先在Notebook记录新一轮入库前基线，再执行一次。
scrapy crawl tangshi -a phase=4 -O data/tangshi_mysql.json -s LOG_FILE=logs/phase4.log
```

同一爬虫用 `phase` 参数保留四阶段逻辑；第三、四阶段的采集和正文解析相同，第四阶段才启用数据库管道。手动开启新一轮时，在Notebook“数据库准备”单元把 `PREPARE_NEW_RUN = ...` 一行临时改为 `PREPARE_NEW_RUN = True` 并仅执行该单元，随即恢复原行、保存，再运行一次第四阶段并执行入库核对。一键脚本自动完成这些步骤。

## 文件说明

| 文件或目录 | 用途 |
|---|---|
| `run_lab.py` | 在课程Terminal一键运行四阶段与核对 |
| `实验核对.ipynb` | 真实网页、CSV、JSON、数据库和日志核对代码及输出 |
| `实验报告-Scrapy版.md` | 按教师模板填写的实验报告 |
| `images/` | 四阶段、实际运行结果及只读SQL查询截图 |
| `shici/scrapy.cfg` | Scrapy工程入口 |
| `shici/shici/` | Item、爬虫、配置和逐条入库管道 |
| `shici/data/` | 1份CSV、详情JSON、本轮MySQL JSON |
| `shici/logs/` | 四阶段日志、第一阶段打印输出、入库前基线和必要调试证据 |

入口使用实际可访问的 `http://www.bspider.top/gushiwen/ts/`。本次调试曾发现不带末尾 `/` 的地址返回HTTP 530，相关失败日志保留为 `debug_530.log`；最终阶段日志以真实采集条数和核对结果为准。

实际运行与数据库证据见报告中的 `10_run_result.jpg`、`11_mysql_query.jpg` 和 `12_mysql_rows.jpg`。数据库截图是在Jupyter Terminal中通过PyMySQL连接MySQL后执行SELECT及SHOW只读查询所得，并非mysql命令行客户端；只读查询展示库名、表结构、总数20及本轮最新10条记录，没有新增数据。

GitHub：本次将lab04学生成果与实验报告一并提交到原作业仓库，上传后核实结果。学习通：尚未提交原仓库链接。提交内容排除本地凭据、原始教学资料及其他实验的已有改动。
