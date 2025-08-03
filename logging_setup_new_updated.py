import logging
import os
import shutil
from logging.handlers import RotatingFileHandler
from datetime import datetime
import pytz  # pip install pytz

IST = pytz.timezone('Asia/Kolkata')

class ISTFormatter(logging.Formatter):
    """Custom formatter to use Indian Standard Time (IST) in logs."""
    def formatTime(self, record, datefmt=None):
        dt = datetime.fromtimestamp(record.created, IST)
        return dt.strftime(datefmt or "%Y-%m-%d %H:%M:%S")


class LoggerHandler:
    """
    Logger handler to manage daily log folders, per-level files, and cleanup.
    """
    LogDir = os.path.join(os.path.dirname(__file__), "logs")

    def __init__(self):
        self.handlers = {}
        if not os.path.exists(self.LogDir):
            os.makedirs(self.LogDir)

    def get_logger(self, file_name=__name__, level=None):
        logger = logging.getLogger(f"{file_name}_{level}")
        if not logger.hasHandlers():
            logger.setLevel(self.get_log_level(level))
        return logger

    def set_formatter(self, level=None):
        formatter = ISTFormatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        log_file = self.get_log_file(level)
        rotating_handler = self.get_rotating_file_handler(log_file)
        rotating_handler.setLevel(self.get_log_level(level))
        rotating_handler.setFormatter(formatter)
        return rotating_handler, formatter

    def stream_handler(self, formatter=None):
        stream_handler = logging.StreamHandler()
        stream_handler.setLevel(logging.DEBUG)
        stream_handler.setFormatter(formatter)
        return stream_handler

    def add_handler(self, logger=None, handler=None):
        if not any(isinstance(h, type(handler)) and getattr(h, 'baseFilename', None) == getattr(handler, 'baseFilename', None) for h in logger.handlers):
            logger.addHandler(handler)

    def get_log_level(self, level):
        levels = {
            "DEBUG": logging.DEBUG,
            "INFO": logging.INFO,
            "WARNING": logging.WARNING,
            "ERROR": logging.ERROR,
            "CRITICAL": logging.CRITICAL
        }
        return levels.get(level.upper(), logging.INFO)

    def get_log_file(self, level):
        date_str = datetime.now(IST).strftime("%Y-%m-%d")
        dated_log_dir = os.path.join(self.LogDir, date_str)
        if not os.path.exists(dated_log_dir):
            os.makedirs(dated_log_dir)

        log_files = {
            "DEBUG": "debug.log",
            "INFO": "info.log",
            "WARNING": "warning.log",
            "ERROR": "error.log",
            "CRITICAL": "critical.log"
        }

        return os.path.join(dated_log_dir, log_files.get(level.upper(), "application.log"))

    def get_rotating_file_handler(self, log_file):
        max_log_size = 30 * 1024 * 1024  # 30 MB
        backup_count = 5
        return RotatingFileHandler(log_file, maxBytes=max_log_size, backupCount=backup_count)

    def cleanup_old_log_dirs(self, keep_days=7):
        """
        Deletes log folders older than `keep_days`.
        """
        today = datetime.now(IST).date()
        for folder_name in os.listdir(self.LogDir):
            folder_path = os.path.join(self.LogDir, folder_name)
            if os.path.isdir(folder_path):
                try:
                    folder_date = datetime.strptime(folder_name, "%Y-%m-%d").date()
                    if (today - folder_date).days > keep_days:
                        shutil.rmtree(folder_path)
                        print(f"Deleted old log folder: {folder_path}")
                except ValueError:
                    # Skip non-date folders
                    continue


def logger_level(level, filename=__name__):
    logger_obj = LoggerHandler()
    logger_obj.cleanup_old_log_dirs(keep_days=7)  # Cleanup called here

    logger = logger_obj.get_logger(file_name=filename, level=level)
    rotating_handler, formatter = logger_obj.set_formatter(level=level)
    stream_handler = logger_obj.stream_handler(formatter=formatter)

    logger_obj.add_handler(logger, rotating_handler)
    logger_obj.add_handler(logger, stream_handler)

    return logger


if __name__ == "__main__":
    # Example usage
    logger_info = logger_level("INFO")
    logger_debug = logger_level("DEBUG")
    logger_warning = logger_level("WARNING")
    logger_error = logger_level("ERROR")
    logger_critical = logger_level("CRITICAL")

    # Sample logs
    logger_info.info("Info level log")
    logger_debug.debug("Debug level log")
    logger_warning.warning("Warning level log")
    logger_error.error("Error level log")
    logger_critical.critical("Critical level log")

