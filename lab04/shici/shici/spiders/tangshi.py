import scrapy
from scrapy.exceptions import CloseSpider
from shici.items import ShiciItem


class TangshiSpider(scrapy.Spider):
    name = "tangshi"
    allowed_domains = ["www.bspider.top"]
    start_urls = ["http://www.bspider.top/gushiwen/ts/"]

    def __init__(self, phase="4", *args, **kwargs):
        super().__init__(*args, **kwargs)
        if str(phase) not in {"1", "2", "3", "4"}:
            raise ValueError("phase 必须为 1、2、3 或 4")
        self.phase = int(phase)

    def parse(self, response):
        rows = response.xpath('//div[@class="typecont"]//span')[:10]
        self.logger.info("列表地址=%s，状态=%s，列表节点数=%s", response.url, response.status, len(rows))
        if len(rows) != 10:
            raise CloseSpider("列表不足10首，请检查网站和XPath")
        if self.phase == 1:
            print("列表节点数：", len(rows), flush=True)

        for row in rows:
            name = row.xpath("./a/text()").get()
            author = row.xpath("./text()").get()
            if author is not None:
                author = author.replace("(", "").replace(")", "").strip()
            if not name or not author:
                raise CloseSpider("列表名称或作者为空")

            # 第一阶段仅打印；第二阶段输出列表Item。
            if self.phase == 1:
                print(name, author, flush=True)
                continue
            item = ShiciItem(name=name, author=author)
            if self.phase == 2:
                yield item
                continue

            # 第三、四阶段共用详情解析；每个Request携带自己的Item。
            href = row.xpath("./a/@href").get()
            if not href:
                raise CloseSpider("详情链接缺失")
            yield scrapy.Request(
                response.urljoin(href),
                meta={"kk": item},
                callback=self.parse_detail,
            )

    def parse_detail(self, response):
        item = response.meta["kk"]
        if not response.xpath('//div[@class="contson"]'):
            raise CloseSpider("详情正文容器缺失")
        content = response.xpath('string(//div[@class="contson"])').get()
        content = content.replace("\n", "").replace(" ", "")
        if not content.strip():
            raise CloseSpider("详情正文为空")
        item["content"] = content
        yield item
