import pymysql


class MySQLPipeline:
    """教材的逐条参数化插入：重复运行会继续新增，不清表、不去重。"""

    @classmethod
    def from_crawler(cls, crawler):
        pipeline = cls()
        pipeline.settings = crawler.settings
        pipeline.db_conn = None
        pipeline.db_cur = None
        return pipeline

    def open_spider(self):
        cfg = self.settings
        if not cfg.get("MYSQL_DB_PASSWORD"):
            raise ValueError("请先在工程 .env 中设置 SHICI_MYSQL_PASSWORD")
        self.db_conn = pymysql.connect(
            host=cfg.get("MYSQL_DB_HOST"),
            port=cfg.getint("MYSQL_DB_PORT"),
            user=cfg.get("MYSQL_DB_USER"),
            password=cfg.get("MYSQL_DB_PASSWORD"),
            database=cfg.get("MYSQL_DB_NAME"),
            charset="utf8mb4",
        )
        self.db_cur = self.db_conn.cursor()

    def process_item(self, item):
        values = (item["name"], item["author"], item["content"])
        sql = "INSERT INTO tangshi(name,author,content) VALUES(%s,%s,%s)"
        try:
            self.db_cur.execute(sql, values)
            self.db_conn.commit()
        except Exception:
            self.db_conn.rollback()
            raise
        return item

    def close_spider(self):
        if self.db_cur is not None:
            self.db_cur.close()
        if self.db_conn is not None:
            self.db_conn.close()
