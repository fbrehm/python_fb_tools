#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@summary: The module for the ConfigOptionsInifile object.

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
from ..descriptors import StringArrayDescriptor
from ..xlate import XLATOR

__version__ = "0.2.0"
LOG = logging.getLogger(__name__)

_ = XLATOR.gettext


# =============================================================================
class ConfigOptionsInifile(BaseConfigOptions):
    """A class for encapsulating all options for reading an inifile."""

    _argparse_prefix = "inifile"

    # Default values for the particular options
    _defaults = {}
    _defaults["allow_no_value"] = False
    _defaults["comment_prefixes"] = ["#", ";"]
    _defaults["delimiters"] = ["=", ":"]
    _defaults["empty_lines_in_values"] = True
    _defaults["extended_interpolation"] = False
    _defaults["inline_comment_prefixes"] = None
    _defaults["strict"] = True

    # Argparse help texts for the particular options
    _doc = {}
    _doc["allow_no_value"] = _("Allow keys without values in inifiles.")
    _doc["comment_prefixes"] = _("The prefixes for comment lines in inifiles.")
    _doc["delimiters"] = _(
        "The delimiters of inifiles for delimit keys from values within a section."
    )
    _doc["empty_lines_in_values"] = _("Allow multi-line values in inifiles.")
    _doc["extended_interpolation"] = _("Use ExtendedInterpolation for interpolation of inifiles.")
    _doc["inline_comment_prefixes"] = _("The inline prefixes for comment lines in inifiles.")
    _doc["strict"] = _(
        "Perform strict parsing of inifiles without duplicated sections or options."
    )

    # Descriptors for the particular options
    allow_no_value = BooleanDescriptor(
        name="allow_no_value", default_value=_defaults["allow_no_value"]
    )
    comment_prefixes = StringArrayDescriptor(
        name="comment_prefixes",
        default_value=_defaults["comment_prefixes"],
        stripped=True,
        not_empty=True,
    )
    delimiters = StringArrayDescriptor(
        name="delimiters",
        stripped=True,
        not_empty=True,
        maybe_none=True,
        default_value=_defaults["delimiters"],
    )
    empty_lines_in_values = BooleanDescriptor(
        name="empty_lines_in_values", default_value=_defaults["empty_lines_in_values"]
    )
    extended_interpolation = BooleanDescriptor(
        name="extended_interpolation", default_value=_defaults["extended_interpolation"]
    )
    inline_comment_prefixes = StringArrayDescriptor(
        name="inline_comment_prefixes",
        stripped=True,
        not_empty=True,
        maybe_none=True,
        default_value=_defaults["inline_comment_prefixes"],
    )
    strict = BooleanDescriptor(name="strict", default_value=_defaults["strict"])

    # -------------------------------------------------------------------------
    def __repr__(self):
        """Typecasting into a string for reproduction."""
        return super(ConfigOptionsInifile, self).__repr__()


# =============================================================================
if __name__ == "__main__":

    pass

# =============================================================================

# vim: tabstop=4 expandtab shiftwidth=4 softtabstop=4
