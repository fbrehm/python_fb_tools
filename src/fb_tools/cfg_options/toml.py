#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@summary: The module for the ConfigOptionsToml object.

@author: Frank Brehm
@contact: frank@brehm-online.com
@copyright: © 2018 - 2026 by Frank Brehm, Berlin
"""

from __future__ import absolute_import

# Standard modules
import logging

# Own modules
from . import BaseConfigOptions
from ..descriptors import IntegerDescriptor
from ..xlate import XLATOR

__version__ = "0.2.0"
LOG = logging.getLogger(__name__)

_ = XLATOR.gettext


# =============================================================================
class ConfigOptionsToml(BaseConfigOptions):
    """A class for encapsulating all options for generating a toml output."""

    _argparse_prefix = "toml"

    # Default values for the particular options
    _defaults = {}
    _defaults["indent"] = 4

    # Argparse help texts for the particular options
    _doc = {}
    _doc["indent"] = _("The indention of toml output. It takes a non negative number.")

    # Descriptors for the particular options
    indent = IntegerDescriptor(
        name="indent", lower_limit=0, maybe_none=True, default_value=_defaults["indent"]
    )

    # -------------------------------------------------------------------------
    def __repr__(self):
        """Typecasting into a string for reproduction."""
        return super(ConfigOptionsToml, self).__repr__()


# =============================================================================
if __name__ == "__main__":

    pass

# =============================================================================

# vim: tabstop=4 expandtab shiftwidth=4 softtabstop=4
