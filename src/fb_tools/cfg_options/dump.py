#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@summary: The module for the ConfigOptionsDump object.

@author: Frank Brehm
@contact: frank@brehm-online.com
@copyright: © 2018 - 2026 by Frank Brehm, Berlin
"""

from __future__ import absolute_import

# Standard modules
import logging
import shutil

# Own modules
from . import BaseConfigOptions
from .. import DEFAULT_TERMINAL_HEIGHT, DEFAULT_TERMINAL_WIDTH
from .. import MAX_TERM_WIDTH
from .. import MIN_TERM_WIDTH
from ..descriptors import BooleanDescriptor
from ..descriptors import IntegerDescriptor
from ..xlate import XLATOR

__version__ = "0.3.0"
LOG = logging.getLogger(__name__)

_ = XLATOR.gettext


# =============================================================================
class ConfigOptionsDump(BaseConfigOptions):
    """A class for encapsulating all options for generating a dumped output."""

    min_width = MIN_TERM_WIDTH
    max_width = MAX_TERM_WIDTH

    term_size = shutil.get_terminal_size((DEFAULT_TERMINAL_WIDTH, DEFAULT_TERMINAL_HEIGHT))

    _argparse_prefix = "dump"

    # Default values for the particular options
    _defaults = {}
    _defaults["compact"] = False
    _defaults["depth"] = None
    _defaults["indent"] = 4
    _defaults["sort_dicts"] = True
    _defaults["underscore_numbers"] = False
    _defaults["width"] = term_size.columns

    # Argparse help texts for the particular options
    _doc = {}
    _doc["compact"] = _(
        "If False, each item of a sequence will be formatted on a separate line, otherwise as "
        "many items as will fit within the width will be formatted on each output line."
    )
    _doc["depth"] = _("The number of nesting levels which may be printed.")
    _doc["indent"] = _("The amount of indentation added for each nesting level.")
    _doc["sort_dicts"] = _("Dictionaries will be outputted sorted by key.")
    _doc["underscore_numbers"] = _(
        "Integers will be formatted with the {!r} character for a thousands separator."
    ).format("_")
    _doc["width"] = _("The desired maximum number of characters per line in the output.")

    # Descriptors for the particular options
    compact = BooleanDescriptor(name="compact", default_value=_defaults["compact"])
    depth = IntegerDescriptor(
        name="depth", lower_limit=1, maybe_none=True, default_value=_defaults["depth"]
    )
    indent = IntegerDescriptor(name="indent", lower_limit=0, default_value=_defaults["indent"])
    sort_dicts = BooleanDescriptor(name="sort_dicts", default_value=_defaults["sort_dicts"])
    underscore_numbers = BooleanDescriptor(
        name="underscore_numbers", default_value=_defaults["underscore_numbers"]
    )
    width = IntegerDescriptor(
        name="width",
        lower_limit=min_width,
        upper_limit=max_width,
        default_value=_defaults["width"],
    )

    # -------------------------------------------------------------------------
    def __repr__(self):
        """Typecasting into a string for reproduction."""
        return super(ConfigOptionsDump, self).__repr__()


# =============================================================================
if __name__ == "__main__":

    pass

# =============================================================================

# vim: tabstop=4 expandtab shiftwidth=4 softtabstop=4 list
