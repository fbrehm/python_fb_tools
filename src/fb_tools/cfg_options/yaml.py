#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@summary: The module for the ConfigOptionsYaml object.

@author: Frank Brehm
@contact: frank@brehm-online.com
@copyright: © 2018 - 2026 by Frank Brehm, Berlin
"""

from __future__ import absolute_import

# Standard modules
import logging

# Own modules
from . import BaseConfigOptions
from .. import MAX_INDENT
from .. import MAX_TERM_WIDTH
from .. import MIN_INDENT
from .. import MIN_TERM_WIDTH
from ..descriptors import BooleanDescriptor
from ..descriptors import IntegerDescriptor
from ..descriptors import StringDescriptor
from ..xlate import DEFAULT_LOCALE
from ..xlate import XLATOR
from ..xlate import format_list

__version__ = "0.4.0"
LOG = logging.getLogger(__name__)

_ = XLATOR.gettext


# =============================================================================
class ConfigOptionsYaml(BaseConfigOptions):
    """A class for encapsulating all options for generating a yaml output."""

    _argparse_prefix = "yaml"

    min_width = MIN_TERM_WIDTH
    max_width = MAX_TERM_WIDTH
    min_indent = MIN_INDENT
    max_indent = MAX_INDENT

    # Default values for the particular options
    _defaults = {}
    _defaults["allow_unicode"] = True
    _defaults["canonical"] = False
    _defaults["explicit_end"] = False
    _defaults["explicit_start"] = True
    _defaults["flow_style"] = False
    _defaults["indent"] = 2
    _defaults["line_break"] = None
    _defaults["style"] = None
    _defaults["width"] = 99

    avail_linebreaks = ["\n", "\r", "\r\n"]
    avail_styles = ["", "'", '"', "|", ">"]

    style_list_xlated = format_list([None] + avail_styles, do_repr=True, locale=DEFAULT_LOCALE)
    linebreak_list_xlated = format_list(
        [None] + avail_linebreaks, do_repr=True, locale=DEFAULT_LOCALE
    )

    # Argparse help texts for the particular options
    _doc = {}
    _doc["allow_unicode"] = _("Are Unicode characters allowed in YAML output.")
    _doc["canonical"] = _("Include export tag type in YAML output.")
    _doc["explicit_end"] = _("Should be added an explicite end in YAML output.")
    _doc["explicit_start"] = _("Should be added an explicite start in YAML output.")
    _doc["flow_style"] = _("Print a collection as flow in YAML output.")
    _doc["indent"] = _(
        "The indention level in number of characters. The number must be laying between "
        "{min} and {max}."
    ).format(min=min_indent, max=max_indent)
    _doc["line_break"] = _(
        "The linebreak used to generate the YAML output, must be one of {}."
    ).format(linebreak_list_xlated)
    _doc["style"] = _("The style of the scalars in YAML output, may be be one of {}.").format(
        style_list_xlated
    )
    _doc["width"] = _("The maximum width of generated lines on YAML output.")

    # Descriptors for the particular options
    allow_unicode = BooleanDescriptor(
        name="allow_unicode", default_value=_defaults["allow_unicode"]
    )
    canonical = BooleanDescriptor(name="canonical", default_value=_defaults["canonical"])
    explicit_end = BooleanDescriptor(name="explicit_end", default_value=_defaults["explicit_end"])
    explicit_start = BooleanDescriptor(
        name="explicit_start", default_value=_defaults["explicit_start"]
    )
    flow_style = BooleanDescriptor(name="flow_style", default_value=_defaults["flow_style"])
    indent = IntegerDescriptor(
        name="indent",
        lower_limit=min_indent,
        upper_limit=max_indent,
        default_value=_defaults["indent"],
    )
    line_break = StringDescriptor(
        name="line_break",
        maybe_none=True,
        stripped=True,
        not_empty=True,
        choices=avail_linebreaks,
        default_value=_defaults["line_break"],
    )
    style = StringDescriptor(
        name="style",
        maybe_none=True,
        stripped=True,
        not_empty=True,
        choices=avail_styles,
        default_value=_defaults["style"],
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
        return super(ConfigOptionsYaml, self).__repr__()


# =============================================================================
if __name__ == "__main__":

    pass

# =============================================================================

# vim: tabstop=4 expandtab shiftwidth=4 softtabstop=4 list
