"""Nintendo Switch controller integration for Cynthia."""

import logging

from cynthia.utils.log import register_verbose_loggers

logging.getLogger("nxbt").setLevel(logging.INFO)
register_verbose_loggers("cynx.nxbt.steps", "cynx.nxbt.encounters")
