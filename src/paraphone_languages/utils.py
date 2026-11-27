import logging
from logging import Formatter, StreamHandler

logger = logging.getLogger("paraphone_languages")
logger.setLevel(logging.DEBUG)
_handler = StreamHandler()
_handler.setLevel(logging.INFO)
_handler.setFormatter(Formatter("[%(levelname)s] %(message)s"))
logger.addHandler(_handler)
