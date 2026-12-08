# 实验四报告：古诗词采集（Scrapy版）

- 班级：数据1241
- 姓名：李翔宇
- 学号：112404260129
- 实验总学时：4课时（每阶段1课时）
- 第1课时实验日期：2026-12-08
- 第2课时实验日期：2026-12-08
- 第3课时实验日期：2026-12-08
- 第4课时实验日期：2026-12-08
- Python、Scrapy、MySQL实际版本：Python 3.12.3、Scrapy 2.19.0、MySQL 8.4.11；pandas 3.0.5。
- GitHub原作业仓库链接：<https://github.com/xiangyuli88x/bigdata-collection-labs-112404260129>

本实验依据教师提供的Scrapy版实验指导书完成，原始教学资料仅在本地保留，不随学生成果上传。四阶段在同一天依次完成，沿用同一 `shici` 工程；用 `phase` 参数保留各阶段运行方式，第三、四阶段共用详情解析。Notebook保存实际核对代码和输出，Scrapy均作为Terminal中的独立进程启动。

## 第一阶段：建立工程、分析列表（第1课时，单元1—3）

### 1. 环境与工程

- 启动方式：沿用已经运行的课程Docker工作区和MySQL服务，在Jupyter环境中运行Scrapy，不在Windows另装Scrapy。
- Terminal中实际工作目录：`/home/pwuser/workspace/bigdata-collection-labs-112404260129/lab04/shici`。
- `scrapy.cfg` 的位置：上述外层工程目录下的 `scrapy.cfg`。
- 工程名与爬虫名：工程 `shici`，爬虫 `tangshi`。
- `scrapy list` 的结果：`tangshi`。

**截图：** 版本、工程目录和爬虫名称。

![环境版本与工程位置](images/01_environment.jpg)

课程容器实际使用Python 3.12.3和Scrapy 2.19.0，未升级依赖。工程放在原GitHub作业仓库的 `lab04` 中，因此容器路径比指导书示例多一层仓库目录，运行Scrapy时仍以含 `scrapy.cfg` 的外层目录为准。

### 2. 网页分析与列表解析

| 目标 | HTML位置或属性 | 实际使用的XPath | 为什么这样写 |
|---|---|---|---|
| 一首诗的节点 | `div.typecont` 内的 `span` | `//div[@class="typecont"]//span`，再取 `[:10]` | 每个span对应一首诗，只处理前10首 |
| 名称 | 当前span内a标签的文本 | `./a/text()` | 当前a标签文本是诗名 |
| 作者 | span的直接文本 | `./text()` | 括号中的作者是a标签后的兄弟文本 |
| 详情链接 | a标签的href属性 | `./a/@href` | 属性中存相对路径，需要补全域名 |

- 列表页实际地址、状态或跳转：`http://www.bspider.top/gushiwen/ts/`，最终采集状态200。首次请求不带末尾 `/` 的地址时出现530，修正为实际可访问的规范地址后正常。
- 本轮找到的节点数：10。
- 为什么作者不能用 `a/text()` 提取：a内部只有诗名，例如“行宫”；`(元稹)` 是span的直接文本，不在a内部。
- 为什么字段提取用 `row.xpath()` 而不是从整张页面重新取第一条：row已经定位到当前诗词，在当前节点继续取名称和作者才能保持一一对应；从整张response取第一条会反复得到同一首诗。

**截图：** 一个真实HTML节点、关键XPath和10组名称作者输出。

列表页真实HTML节点、状态码与第一阶段10组输出见上方“环境版本与工程位置”截图。

![爬虫中的列表与详情代码](images/03_spider.jpg)

![列表定位与分阶段输出代码](images/03_list_code.jpg)

真实节点为 `<span><a href="/gushiwen/ts/shiwenv_45c396367f59" target="_blank">行宫</a>(元稹)</span>`。第一阶段只打印10组名称和作者，输出另存为 `shici/logs/phase1_output.txt`，此阶段没有输出Item，日志中无10条Item计数是正常的。

## 第二阶段：列表数据与CSV（第2课时，单元4—6）

### 1. Item与输出

- Item中声明的字段：`name`、`author`、`content`、`url`，均使用 `scrapy.Field()` 声明。
- 本阶段实际赋值的字段：`name`、`author`。`content` 留给详情阶段，`url` 仅沿用教材声明，不赋值、不导出。
- `yield item` 所在位置：`parse()` 的for循环中，`self.phase == 2` 分支末尾；每首诗新建一个 `ShiciItem`。
- 解释 `print()` 和 `yield` 的区别：print只显示内容；yield把Item交给Scrapy的导出器或管道处理。循环中的yield可以连续输出10条，不会像return那样在第一条时结束函数。

**截图：** Item定义和输出代码。

![Item字段定义](images/04_items.jpg)

![Item字段与CSV核对](images/04_items_csv.jpg)

Item的字段声明只规定可用键，不代表字段已经有值。本阶段仅输出名称、作者两列，正文在后续详情回调中补入。

### 2. CSV保存与回读

- 实际运行命令：

```bash
scrapy crawl tangshi -a phase=2 -s LOG_FILE=logs/phase2.log -s 'ITEM_PIPELINES={}' -O data/tangshi_list.csv -s FEED_EXPORT_FIELDS=name,author -s FEED_EXPORT_ENCODING=utf-8-sig
```

- CSV路径：`shici/data/tangshi_list.csv`。
- 编码与表头顺序：`utf-8-sig`，表头为 `name,author`；只在本次CSV命令中设置BOM编码，JSON继续使用UTF-8。
- CSV回读记录数（不含表头）：10。
- 缺失数量与不同名称数量：名称缺失0、作者缺失0；不同诗名10个。
- `phase2.log` 的 `item_scraped_count`：10。

| 样本 | 诗名 | 作者 | 与网页是否一致 | 差异与处理 |
|---|---|---|---|---|
| 第一条 | 行宫 | 元稹 | 一致 | 无差异 |
| 中间一条（第5条） | 杂诗 | 王维 | 一致 | 无差异 |
| 最后一条 | 哥舒歌 | 西鄙人 | 一致 | 无差异 |

**截图：** 实际表头、pandas回读结果及统计，见上图。

CSV由Scrapy导出，pandas只负责读取和验证。Notebook不仅检查10条、无缺失和诗名唯一，还将CSV的名称、作者及顺序与本次实时列表网页逐条对照。

## 第三阶段：详情请求与正文（第3课时，单元7—9）

### 1. 请求与数据传递

- 一条真实相对链接：`/gushiwen/ts/shiwenv_45c396367f59`。
- 补全后的实际请求地址：`http://www.bspider.top/gushiwen/ts/shiwenv_45c396367f59`。
- Request中meta的键名和保存的对象：`meta={"kk": item}`，键名为 `kk`，值是当前诗词的Item。
- callback指定的方法：`self.parse_detail`。
- 接收Item的位置：`parse_detail()` 中的 `item = response.meta["kk"]`。
- 为什么callback后面不加括号：传入的是方法对象，等详情响应到达后由Scrapy调用；加括号会在当前代码执行时立即调用。
- 为什么不能用一个全局变量保存“当前诗名”：请求的完成顺序可能变化，多个响应共享一个变量会把诗名与正文串错；每个Request携带自己的Item可以保持对应关系。
- 本阶段在哪里输出完整Item，列表回调中原有的 `yield item` 怎样处理：详情回调补齐content后才 `yield item`；列表的Item输出仅保留在第二阶段分支，第三、四阶段列表回调改为输出Request，不同时输出缺正文的Item。

**截图：** Request、meta、callback和完整Item输出见 `images/03_spider.jpg`。

`response.urljoin(href)` 根据实际响应地址补全相对链接，与教材手动补域名的结果一致。每条请求带自己的名称和作者，详情响应中只需补正文。

### 2. 正文与JSON核对

- 正文XPath：`string(//div[@class="contson"])`。
- 使用 `string(...)` 的原因：取得正文容器及其后代节点的全部文本，保留 `<br>` 前后的诗句，避免只取到第一段文本。
- 正文清洗去掉哪些字符，保留哪些内容：去掉换行符 `\n` 和普通空格；保留标点、汉字及网站的异文注释，例如《山中送别》的 `(明年一作：年年)`。
- JSON路径：`shici/data/tangshi_detail.json`。
- 实际记录数、缺失数、不同名称数量：10条，name/author/content均无缺失、无空白值，诗名10种。

```bash
scrapy crawl tangshi -a phase=3 -s LOG_FILE=logs/phase3.log -s 'ITEM_PIPELINES={}' -O data/tangshi_detail.json
```

| 诗名 | 作者是否正确 | 正文是否完整 | `<br>`前后诗句是否都保留 | 差异与处理 |
|---|---|---|---|---|
| 行宫 | 是，元稹 | 是 | 是，包含“寥落古行宫”至“闲坐说玄宗” | 无差异 |
| 杂诗 | 是，王维 | 是 | 是，包含“君自故乡来”至“寒梅著花未” | 无差异 |
| 哥舒歌 | 是，西鄙人 | 是 | 是，包含“北斗七星高”至“不敢过临洮” | 无差异 |

**截图：** 正文HTML、解析代码、统计和3首诗的网页与结果对照。

![详情正文HTML与三首网页对照](images/05_detail_html.jpg)

![JSON完整性核对](images/06_json.jpg)

Notebook实时请求这3首诗的详情页，展示真实contson HTML，并将清洗后的网页正文与JSON逐字比较。JSON输出顺序与列表顺序不同属于正常现象，核对时按诗名关联，第三阶段日志实际请求11页并输出10条完整Item。

## 第四阶段：MySQL入库与验证（第4课时，单元10—13）

### 1. 连接与建表

| 参数 | 实际值（密码打码） | 含义 |
|---|---|---|
| host | `mysql` | 同一课程Docker网络中的数据库服务名 |
| port | `3306` | 容器网络中的MySQL端口 |
| user | `student` | 课程教学账号 |
| password | ****** | 从本地忽略的 `shici/.env` 读取，不写进报告和版本库 |
| database | `smartpark_lab` | 课程教学数据库 |

- 为什么host使用服务名而不是localhost：爬虫和MySQL位于不同容器，工作区中的localhost指工作区自身；Docker网络中通过服务名mysql访问数据库容器。
- 建表执行结果；已有表是否保留：最初检查没有tangshi表，Notebook执行 `CREATE TABLE IF NOT EXISTS` 建表；以后重复执行保留已有表和数据，未清表、未删除数据库卷。
- 表中id的作用：自增主键，用来标识每条记录；INSERT不填写id，本轮核对还用入库前最大id筛选新增记录。

```sql
CREATE TABLE IF NOT EXISTS tangshi (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    author VARCHAR(100) NOT NULL,
    content TEXT NOT NULL
) CHARACTER SET utf8mb4;
```

**截图：** 配置、建表及本轮入库前条数。

![数据库配置与逐条入库管道](images/07_pipeline.jpg)

![脱敏的数据库设置与管道启用](images/07_settings.jpg)

![数据库准备与建表代码](images/08_schema.jpg)

![本轮入库前基线](images/08_prepare.jpg)

![数据库前后计数与字段核对](images/08_database.jpg)

配置文件只保留读取密码的代码，不显示密码值。Notebook记录真实入库前计数和最大id，并写入 `logs/before_run.json`，复验时读取这个基线，不把入库后的计数冒充入库前计数。

### 2. 管道与字段对应

- 连接在哪个方法建立：`open_spider()`，每次爬虫启动建立一次连接和游标。
- 单条数据在哪个方法处理：`process_item()`，收到完整Item后执行一次INSERT并提交。
- 管道类怎样在settings.py中启用：`ITEM_PIPELINES = {"shici.pipelines.MySQLPipeline": 300}`；前三阶段用命令行空字典覆盖，第四阶段使用有效配置。
- `commit()` 和 `return item` 分别有什么作用：commit提交本条数据库写入；return item把处理后的Item交回Scrapy，使本轮JSON仍能正常导出。异常时rollback并继续向上抛出错误，结束时关闭游标和连接。

| SQL列名（按顺序） | 对应Item键 | 对应values中第几个值 |
|---|---|---|
| name | `item["name"]` | 第1个 |
| author | `item["author"]` | 第2个 |
| content | `item["content"]` | 第3个 |

```python
values = (item["name"], item["author"], item["content"])
sql = "INSERT INTO tangshi(name,author,content) VALUES(%s,%s,%s)"
self.db_cur.execute(sql, values)
self.db_conn.commit()
return item
```

**截图：** 管道代码、参数化SQL及启用配置见 `images/07_pipeline.jpg`。

本实验仍按教材逐条插入，没有改成批量或跨轮去重。适配当前Scrapy 2.19时，通过 `from_crawler()` 保存settings，管道方法不再接收已弃用的spider参数，避免参数弃用警告。

### 3. 本轮入库核对

- 本轮实际运行命令：

```bash
scrapy crawl tangshi -a phase=4 -s LOG_FILE=logs/phase4.log -O data/tangshi_mysql.json
```

- 入库前条数：10（2026-12-08 15:23:02，入库前最大id为10，时间为北京时间）。
- 入库后条数：20。
- 本轮新增条数：10，入库前最大id之后的记录也为10条。
- 本轮JSON路径和条数：`shici/data/tangshi_mysql.json`，10条完整诗词。
- 最后10条数据库记录与JSON是否逐字段一致：是，名称、作者、正文全部一致；本轮JSON与第三阶段JSON的三个字段也完全一致。
- 是否出现ERROR或弃用警告，分别怎样处理：最终四阶段日志均无ERROR、无WARNING或Deprecation提示。本轮第四阶段出现2次HTTP 502，Scrapy自动重试后获得11个200响应并输出10条Item；初始530失败另行保留，修正入口后重新真实采集。当前管道采用Scrapy 2.19签名，无spider参数弃用警告。
- 若误运行多次、站点变化或未达到10条，如实说明：首次无末尾斜杠的地址返回530，未产生有效数据，修正后首次成功入库由0条增加至10条。随后在Jupyter Terminal实际重跑四阶段脚本，本轮于15:23:02重新记录10条、最大id为10的真实基线，再执行一次MySQL采集，增加至20条；保留了首次10条，没有清表或修改计数凑数量。

**截图：** 前后计数与逐字段比较见 `images/08_database.jpg`。

核对同时检查数据库总数差值、入库前最大id之后的新增记录、最后10条记录以及两份JSON的三个字段。比较时先按相同字段组成元组并排序，避免详情请求完成顺序影响判断。

![四阶段日志核对](images/09_logs.jpg)

最终日志核对要求各阶段正常结束，第二至第四阶段均为10条，且没有ERROR。保留的 `debug_530.log` 是用于说明修正过程的初始失败记录，不作为成功证据。

![Jupyter Terminal实际运行与核对结果](images/10_run_result.jpg)

图中为课程Jupyter Terminal中四阶段脚本的实际运行与核对结果，采集由独立Scrapy进程完成。终端里的IPKernelApp TCP提示来自Notebook内核启动，随后各核对单元正常执行；四阶段Scrapy日志均无ERROR。此次重跑使用新记录的真实基线，数据库由10条增加至20条，本轮新增10条，文件、网页与数据库核对通过。

![通过PyMySQL查询MySQL库、表结构和记录总数](images/11_mysql_query.jpg)

图中通过PyMySQL连接课程MySQL，执行SELECT与SHOW，查看当前数据库、tangshi表结构和20条记录的实际总数；界面为Jupyter Terminal。查询只读取数据库，没有执行INSERT、清表或其他数据写入，因此不会新增诗词记录。

![通过PyMySQL执行SQL查看本轮最新10条记录](images/12_mysql_rows.jpg)

图中在PyMySQL连接中执行SELECT，读取本轮id为11至20的最新10条记录，展示实际MySQL中的名称、作者和正文。查询结果对应本轮JSON，读取过程没有新增数据，逐字段一致性由Notebook中的比较代码核对。

## 四个代码理解题

1. 找到获取所有诗词节点和提取名称、作者的代码，解释 `response.xpath()` 与 `row.xpath()` 的区别。

答：`rows = response.xpath('//div[@class="typecont"]//span')[:10]` 从整张列表响应定位前10个诗词节点；循环中 `row.xpath('./a/text()')` 提取当前诗名，`row.xpath('./text()')` 提取当前作者。response的范围是整页，row的范围是当前一首诗，不能在循环中反复从整页取第一条。

2. 找到详情Request和回调函数的代码，说明Item怎样从列表页传给详情页，以及完整Item在哪里输出。

答：列表页先创建Item并赋name、author，然后用 `scrapy.Request(response.urljoin(href), meta={"kk": item}, callback=self.parse_detail)` 发出请求。详情回调用 `response.meta["kk"]` 取回同一个Item，补入content后在 `parse_detail()` 末尾yield；第三、四阶段的列表回调只输出Request。

3. 找到正文XPath和清洗代码，解释为什么使用 `string(...)`，怎样验证没有漏掉后半首诗。

答：`response.xpath('string(//div[@class="contson"])').get()` 取得整个正文容器文本，再用 `replace("\n", "").replace(" ", "")` 清洗换行和空格。Notebook实时读取《行宫》《杂诗》《哥舒歌》的contson HTML，对照br前后句子并与JSON全文逐字比较，因此能检查只保留半首诗的问题，标点和异文注释则原样保留。

4. 找到INSERT和提交代码，说明三个字段怎样对应SQL占位符；解释为什么重复运行仍可能重复入库，以及 `-O` 是否会清空数据库。

答：INSERT列顺序为name、author、content，values元组按相同顺序提供三个值，`execute(sql, values)` 将它们对应到三个 `%s`，`commit()` 保存本条写入。表只有自增id主键，没有诗名唯一约束或跨轮去重逻辑，所以重复运行仍会新增同样的诗词；Scrapy单轮请求去重不等于数据库跨轮去重，`-O` 仅覆盖指定CSV/JSON文件，不会清空数据库。

## 问题处理与AI使用

| 实际问题或报错 | 定位证据 | 修改位置与原因 | 重新验证结果 |
|---|---|---|---|
| 列表地址不带末尾 `/` 时返回HTTP 530，进程结束但结果为0条 | `logs/debug_530.log` 中状态530和response_ignored，不能只看finished | 将爬虫和网页核对入口改为实际可访问的规范地址 `http://www.bspider.top/gushiwen/ts/`；一键脚本增加阶段条数和日志检查 | 第一、二阶段列表状态200，第三阶段11个200响应，CSV与详情JSON各10条 |
| 本轮第四阶段遇到2次HTTP 502 | `phase4.log` 的 `downloader/response_status_count/502: 2`、`retry/count: 2` | 由Scrapy内置RetryMiddleware按 `RETRY_TIMES=2` 自动重试，未忽略错误页面 | 随后11个200响应、10条Item，最终无ERROR，数据库逐字段核对通过 |
| 直接采用工作区预设MYSQL_PASSWORD时出现1045认证失败 | 初次数据库连接实际返回Access denied，指导书教学凭据连接成功 | 使用本实验独立的SHICI_MYSQL_PASSWORD，从本地忽略文件读取，保留其他课程配置 | 成功连接MySQL 8.4.11；首次准备表时为0条，本轮重跑前真实基线为10条 |
| 需要保留四阶段证据并避免覆盖掉早期逻辑 | 第一阶段仅打印、第二阶段仅输出列表、第三阶段请求详情，逻辑不能混用 | 同一个tangshi.py增加phase参数；前三阶段关闭管道，第三、四阶段只在详情回调输出完整Item | 阶段输出单独保存，保留1份列表CSV和2份详情JSON |

- 是否使用AI；用于哪些位置：使用AI协助补全XPath、Item、详情Request、MySQL管道、Notebook核对代码和一键运行脚本，协助定位530和数据库认证问题、整理报告。
- 对AI建议怎样进行网页、代码或数据核对：实际请求指定网站并查看HTML；CSV对照实时列表，3首详情正文与网页逐字核对；数据库使用入库前后真实计数及三字段比较，检查各阶段日志。报告中的诗词来自真实采集文件，没有手工输入或用AI文本替代采集结果。

## 提交自查

- [x] 四阶段代码已补全，工程文件已保存。
- [x] CSV、两份JSON和必要日志完整。
- [x] Notebook保留真实统计与核对输出，未用手工数据冒充结果。
- [x] 截图与四阶段对应，解释了关键代码。
- [x] 保留已有数据库数据，没有清表凑数量。
- [x] 密码与认证信息已遮挡，未混入教师答案和无关文件。
- [x] GitHub：本次随报告提交到原作业仓库。
- [ ] 学习通：提交原GitHub作业仓库链接。

未完成项及原因：学习通尚未提交原仓库链接。本轮四阶段采集、文件与数据库核对均已通过，当前结果为10条增加至20条；运行结果及只读SQL查询截图随报告保存，工程、报告、数据、日志与截图随本次提交上传到原GitHub仓库。Notebook已保存真实执行输出，额外的SELECT查询与核对未新增数据库记录。
