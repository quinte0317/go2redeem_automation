
import logging

from logging.handlers import RotatingFileHandler
from pathlib import Path


def configure_logger(logs_directory: Path) -> logging.Logger:

    logs_directory.mkdir(
        parents=True,
        exist_ok=True
    )

    log_file = logs_directory / "automation.log"

    logger = logging.getLogger("go2redeem_automation")

    logger.setLevel(logging.INFO)

    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=1_000_000,
        backupCount=5,
        encoding="utf-8"
    )

    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()

    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger
