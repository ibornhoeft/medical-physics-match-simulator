import logging as _std_logging
import os as _std_os

_std_os.environ["STREAMLIT_LOG_LEVEL"] = "error"
_std_logging.getLogger("streamlit").setLevel(_std_logging.ERROR)