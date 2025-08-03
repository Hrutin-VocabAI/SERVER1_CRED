import logging
import os
from logging.handlers import RotatingFileHandler
from datetime import datetime, timedelta
import pytz
import shutil

IST = pytz.timezone('Asia/Kolkata')

class ISTFormatter(logging.Formatter):
    def formatTime(self, record, datefmt=None):
        dt = datetime.fromtimestamp(record.created, IST)
        return dt.strftime(datefmt or "%Y-%m-%d %H:%M:%S")

class LoggerHandler:
    def __init__(self):
        self.handlers = {}
        self.clean_old_logs(days=7)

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

        # Also create overall.log for the day
        overall_log_file = self.get_log_file("OVERALL")
        overall_handler = self.get_rotating_file_handler(overall_log_file)
        overall_handler.setLevel(self.get_log_level(level))
        overall_handler.setFormatter(formatter)

        return [rotating_handler, overall_handler], formatter

    def stream_handler(self, formatter=None):
        stream_handler = logging.StreamHandler()
        stream_handler.setLevel(logging.DEBUG)
        stream_handler.setFormatter(formatter)
        return stream_handler

    def add_handler(self, logger=None, handler=None):
        if isinstance(handler, list):
            for h in handler:
                if not any(isinstance(existing, type(h)) and existing.baseFilename == h.baseFilename for existing in logger.handlers):
                    logger.addHandler(h)
        else:
            if not any(isinstance(h, type(handler)) for h in logger.handlers):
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
        today_str = datetime.now(IST).strftime("%Y-%m-%d")
        log_dir = os.path.join(os.path.dirname(__file__), "logs", today_str)
        os.makedirs(log_dir, exist_ok=True)

        if level.upper() == "OVERALL":
            return os.path.join(log_dir, "overall.log")

        log_files = {
            "DEBUG": "DEBUG.log",
            "INFO": "INFO.log",
            "WARNING": "WARNING.log",
            "ERROR": "ERROR.log",
            "CRITICAL": "CRITICAL.log"
        }

        return os.path.join(log_dir, log_files.get(level.upper(), "application.log"))

    def get_rotating_file_handler(self, log_file):
        max_log_size = 30 * 1024 * 1024  # 30MB
        backup_count = 5

        return RotatingFileHandler(log_file, maxBytes=max_log_size, backupCount=backup_count)

    def clean_old_logs(self, days=7):
        base_log_dir = os.path.join(os.path.dirname(__file__), "logs")
        if not os.path.exists(base_log_dir):
            return

        cutoff_date = datetime.now(IST) - timedelta(days=days)
        for folder in os.listdir(base_log_dir):
            folder_path = os.path.join(base_log_dir, folder)
            if os.path.isdir(folder_path):
                try:
                    #folder_date = datetime.strptime(folder, "%Y-%m-%d")
                    folder_date = IST.localize(datetime.strptime(folder, "%Y-%m-%d"))

                    if folder_date < cutoff_date:
                        shutil.rmtree(folder_path)
                except ValueError:
                    continue  # Skip if not a date-named folder

def logger_level(level, filename=__name__):
    logger_obj = LoggerHandler()
    logger = logger_obj.get_logger(file_name=filename, level=level)

    handlers, formatter = logger_obj.set_formatter(level=level)
    stream_handler = logger_obj.stream_handler(formatter=formatter)

    logger_obj.add_handler(logger, handlers)
    logger_obj.add_handler(logger, stream_handler)

    return logger

if __name__ == "__main__":
    logger_debug = logger_level("DEBUG")
    logger_info = logger_level("INFO")
    logger_warning = logger_level("WARNING")
    logger_error = logger_level("ERROR")
    logger_critical = logger_level("CRITICAL")

    logger_info.info("Logging data at INFO level!")
    logger_debug.debug("Logging data at DEBUG level!")
    logger_warning.warning("Logging data at WARNING level!")
    logger_error.error("Logging data at ERROR level!")
    logger_critical.critical("Logging data at CRITICAL level!")

