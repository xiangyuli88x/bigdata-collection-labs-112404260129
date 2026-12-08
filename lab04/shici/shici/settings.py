"""课程 Docker 中运行；数据库密码保存在本地 .env，提交时忽略。"""
import os
from pathlib import Path

BOT_NAME = "shici"
SPIDER_MODULES = ["shici.spiders"]
NEWSPIDER_MODULE = "shici.spiders"
ROBOTSTXT_OBEY = False  # 仅沿用本次教材练习站设置
CONCURRENT_REQUESTS_PER_DOMAIN = 1
DOWNLOAD_DELAY = 1
DOWNLOAD_TIMEOUT = 30
RETRY_TIMES = 2
TELNETCONSOLE_ENABLED = False
LOG_LEVEL = "INFO"
LOG_FILE_APPEND = False
REMOTE_CONTROL_ENABLED = False
FEED_EXPORT_ENCODING = "utf-8"
FEED_EXPORT_FIELDS = ["name", "author", "content"]
FEED_EXPORT_INDENT = 2

MYSQL_DB_HOST = "mysql"
MYSQL_DB_PORT = 3306
MYSQL_DB_USER = "student"
MYSQL_DB_NAME = "smartpark_lab"
_env_file = Path(__file__).resolve().parents[1] / ".env"
_local_env = {}
if _env_file.exists():
    for _line in _env_file.read_text(encoding="utf-8").splitlines():
        if _line.strip() and not _line.lstrip().startswith("#"):
            _key, _sep, _value = _line.partition("=")
            if _sep:
                _local_env[_key.strip()] = _value.strip()
MYSQL_DB_PASSWORD = os.environ.get("SHICI_MYSQL_PASSWORD", _local_env.get("SHICI_MYSQL_PASSWORD", ""))

# 第一、二、三阶段运行时用 -s ITEM_PIPELINES={} 覆盖为空。
ITEM_PIPELINES = {"shici.pipelines.MySQLPipeline": 300}
