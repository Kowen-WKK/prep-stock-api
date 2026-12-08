import logging
import os
from logging.handlers import RotatingFileHandler

def setup_logging() -> None:
    os.makedirs("logs", exist_ok=True)
    formatter = logging.Formatter("%(asctime)s | %(levelname)-8s | %(name)s | %(message)s")                     # 用上面的格式
    file_handler = RotatingFileHandler(
        "logs/app.log",
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )
    console_handler = logging.StreamHandler()     # 建立終端機的 handler
    console_handler.setFormatter(formatter)       # 套用格式
    file_handler.setFormatter(formatter)          # 檔案的 handler 也要套用
    logging.basicConfig(level=logging.INFO, handlers=[console_handler, file_handler])