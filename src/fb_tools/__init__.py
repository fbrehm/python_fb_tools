#!/bin/env python3
# -*- coding: utf-8 -*-
"""
@summary: A module for common used objects, error classes and functions.

@author: Frank Brehm
@contact: frank@brehm-online.com
@copyright: © 2018 - 2026 by Frank Brehm, Berlin
"""

from __future__ import absolute_import

UTF8_ENCODING = "utf-8"

MAX_TIMEOUT = 3600
MAX_PORT_NUMBER = (2**16) - 1
DEFAULT_ENCODING = UTF8_ENCODING
DEFAULT_TERMINAL_WIDTH = 99
DEFAULT_TERMINAL_HEIGHT = 40

# Minimal usable terminal size
MIN_TERM_WIDTH = 10
# Maximal usable terminal size
MAX_TERM_WIDTH = 4000
# Minimal indention of configuration files
MIN_INDENT = 2
# Maximal indention of configuration files
MAX_INDENT = 10

PROJECT_NAME = "fb-tools"

VALID_DECODE_ERROR_HANDLERS = (
    "strict",
    "ignore",
    "replace",
    "backslashreplace",
    "surrogateescape",
)

VALID_ENCODE_ERROR_HANDLERS = VALID_DECODE_ERROR_HANDLERS[:] + ("xmlcharrefreplace", "namereplace")
DEFAULT_CODING_ERROR_HANDLER = "strict"

# Own modules

from .colcts import CIDict  # noqa: F401
from .colcts import CIStringSet  # noqa: F401
from .colcts import FrozenCIDict  # noqa: F401
from .colcts import FrozenCIStringSet  # noqa: F401
from .colcts import FrozenStringArray  # noqa: F401
from .colcts import StringArray  # noqa: F401
from .descriptors import AddressDescriptor  # noqa: F401
from .descriptors import BooleanDescriptor  # noqa: F401
from .descriptors import DatetimeDescriptor  # noqa: F401
from .descriptors import EncodingDescriptor  # noqa: F401
from .descriptors import FloatDescriptor  # noqa: F401
from .descriptors import IntegerDescriptor  # noqa: F401
from .descriptors import IpAddressDescriptor  # noqa: F401
from .descriptors import IpNetworkDescriptor  # noqa: F401
from .descriptors import PathDescriptor  # noqa: F401
from .descriptors import StringArrayDescriptor  # noqa: F401
from .descriptors import StringDescriptor  # noqa: F401
from .descriptors import VersionDescriptor  # noqa: F401
from .mailaddress import MailAddress, MailAddressList, QualifiedMailAddress  # noqa: F401
from .multi_config import BaseMultiConfig  # noqa: F401

__version__ = "4.0.0"

# vim: ts=4 et list
