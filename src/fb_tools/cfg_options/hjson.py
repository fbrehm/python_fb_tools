#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@summary: The module for the ConfigOptionsHJson object.

@author: Frank Brehm
@contact: frank@brehm-online.com
@copyright: © 2018 - 2026 by Frank Brehm, Berlin
"""

from __future__ import absolute_import

# Standard modules
import logging

# Own modules
from . import BaseConfigOptions
from ..descriptors import BooleanDescriptor
from ..descriptors import IntegerDescriptor
from ..xlate import XLATOR

__version__ = "0.2.0"
LOG = logging.getLogger(__name__)

_ = XLATOR.gettext


# =============================================================================
class ConfigOptionsHJson(BaseConfigOptions):
    """A class for encapsulating all options for generating a hjson output."""

    _argparse_prefix = "hjson"

    # Default values for the particular options
    _defaults = {}
    _defaults["ensure_ascii"] = False
    _defaults["indent"] = None
    _defaults["sort_keys"] = False

    # Argparse help texts for the particular options
    _doc = {}
    _doc["ensure_ascii"] = _(
        "Ensure, the {} output is guaranteed to have all non-ASCII characters escaped."
    ).format("HJSON")
    _doc["indent"] = _(
        "The indention of the {} output. If given an positive integer value, these "
        "number of spaces are indented. I given '0', a negative integer or an empty "
        "string (''), only newlines are inserted. If a non empty string is given, this "
        "will be used as indention to each level. If omitted, the most compact form without "
        "newlines will be generated."
    ).format("HJSON")
    _doc["sort_keys"] = _("Dictionaries will be outputted sorted by key.")

    # Descriptors for the particular options
    ensure_ascii = BooleanDescriptor(name="ensure_ascii", default_value=_defaults["ensure_ascii"])
    indent = IntegerDescriptor(
        name="indent", lower_limit=0, maybe_none=True, default_value=_defaults["indent"]
    )
    sort_keys = BooleanDescriptor(name="sort_keys", default_value=_defaults["sort_keys"])

    # -------------------------------------------------------------------------
    def __repr__(self):
        """Typecasting into a string for reproduction."""
        return super(ConfigOptionsHJson, self).__repr__()


# =============================================================================
if __name__ == "__main__":

    pass

# =============================================================================

# vim: tabstop=4 expandtab shiftwidth=4 softtabstop=4
