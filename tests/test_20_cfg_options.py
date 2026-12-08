#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@summary: Test script (and module) for unit tests on config options classes.

@author: Frank Brehm
@contact: frank@brehm-online.com
@copyright: © 2018 - 2026 Frank Brehm, Berlin
@license: GPL3
"""

import logging
import os
import sys

try:
    import unittest2 as unittest
except ImportError:
    import unittest

libdir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src"))
sys.path.insert(0, libdir)

from general import FbToolsTestcase, get_arg_verbose, init_root_logger

LOG = logging.getLogger("test_cfg_options")


# =============================================================================
class TestConfigOptionClasses(FbToolsTestcase):
    """Testcase for unit tests on config options classes."""

    # -------------------------------------------------------------------------
    def setUp(self):
        """Execute this on setting up before calling each particular test method."""
        if self.verbose >= 1:
            print()
            print()

        self._appname = "test_cfg_options"

    # -------------------------------------------------------------------------
    def test_import_base(self):
        """Test instantiating fb_tools.cfg_options."""
        LOG.info(self.get_method_doc())

        import fb_tools.cfg_options

        LOG.debug(
            "Version of fb_tools.cfg_options: {!r}.".format(fb_tools.cfg_options.__version__)
        )

    # -------------------------------------------------------------------------
    def test_dump_options(self):
        """Test fb_tools.cfg_options.dump for options on dumping a configuration.."""
        LOG.info(self.get_method_doc())

        import fb_tools.cfg_options.dump

        LOG.debug(
            "Version of fb_tools.cfg_options.dump: {!r}.".format(
                fb_tools.cfg_options.dump.__version__
            )
        )

        options = fb_tools.cfg_options.dump.ConfigOptionsDump()

        LOG.debug("ConfigOptionsDump %%r: {!r}".format(options))
        LOG.debug("ConfigOptionsDump %%s: {}".format(options))

        for opt in ("compact", "depth", "indent", "sort_dicts", "underscore_numbers", "width"):
            LOG.debug(
                "Option {o!r}: {t} ({d!r})".format(
                    o=options.argparse_option(opt),
                    t=options.get_property_doc(opt),
                    d=getattr(options, opt),
                )
            )
            self.assertEqual(options.get_default_value(opt), getattr(options, opt))

    # -------------------------------------------------------------------------
    def test_hjson_options(self):
        """Test fb_tools.cfg_options.hjson for options on outout a HJSON configuration.."""
        LOG.info(self.get_method_doc())

        import fb_tools.cfg_options.hjson

        LOG.debug(
            "Version of fb_tools.cfg_options.hjson: {!r}.".format(
                fb_tools.cfg_options.hjson.__version__
            )
        )

        options = fb_tools.cfg_options.hjson.ConfigOptionsHJson()

        LOG.debug("ConfigOptionsHJson %%r: {!r}".format(options))
        LOG.debug("ConfigOptionsHJson %%s: {}".format(options))

        for opt in ("ensure_ascii", "indent", "sort_keys"):
            LOG.debug(
                "Option {o!r}: {t} ({d!r})".format(
                    o=options.argparse_option(opt),
                    t=options.get_property_doc(opt),
                    d=getattr(options, opt),
                )
            )
            self.assertEqual(options.get_default_value(opt), getattr(options, opt))

    # -------------------------------------------------------------------------
    def test_json_options(self):
        """Test fb_tools.cfg_options.json for options on outout a JSON configuration.."""
        LOG.info(self.get_method_doc())

        import fb_tools.cfg_options.json

        LOG.debug(
            "Version of fb_tools.cfg_options.json: {!r}.".format(
                fb_tools.cfg_options.json.__version__
            )
        )

        options = fb_tools.cfg_options.json.ConfigOptionsJson()

        LOG.debug("ConfigOptionsJson %%r: {!r}".format(options))
        LOG.debug("ConfigOptionsJson %%s: {}".format(options))

        for opt in ("ensure_ascii", "indent", "sort_keys"):
            LOG.debug(
                "Option {o!r}: {t} ({d!r})".format(
                    o=options.argparse_option(opt),
                    t=options.get_property_doc(opt),
                    d=getattr(options, opt),
                )
            )
            self.assertEqual(options.get_default_value(opt), getattr(options, opt))

    # -------------------------------------------------------------------------
    def test_inifile_options(self):
        """Test fb_tools.cfg_options.inifile for options on outout a inifile configuration.."""
        LOG.info(self.get_method_doc())

        import fb_tools.cfg_options.inifile

        LOG.debug(
            "Version of fb_tools.cfg_options.inifile: {!r}.".format(
                fb_tools.cfg_options.inifile.__version__
            )
        )

        options = fb_tools.cfg_options.inifile.ConfigOptionsInifile()

        LOG.debug("ConfigOptionsInifile %%r: {!r}".format(options))
        LOG.debug("ConfigOptionsInifile %%s: {}".format(options))

        for opt in ("allow_no_value", "comment_prefixes", "delimiters"):
            LOG.debug(
                "Option {o!r}: {t} ({d!r})".format(
                    o=options.argparse_option(opt),
                    t=options.get_property_doc(opt),
                    d=getattr(options, opt),
                )
            )
            self.assertEqual(options.get_default_value(opt), getattr(options, opt))

    # -------------------------------------------------------------------------
    def test_toml_options(self):
        """Test fb_tools.cfg_options.toml for options on outout a JSON configuration.."""
        LOG.info(self.get_method_doc())

        import fb_tools.cfg_options.toml

        LOG.debug(
            "Version of fb_tools.cfg_options.toml: {!r}.".format(
                fb_tools.cfg_options.toml.__version__
            )
        )

        options = fb_tools.cfg_options.toml.ConfigOptionsToml()

        LOG.debug("ConfigOptionsToml %%r: {!r}".format(options))
        LOG.debug("ConfigOptionsToml %%s: {}".format(options))

        for opt in ("indent",):
            LOG.debug(
                "Option {o!r}: {t} ({d!r})".format(
                    o=options.argparse_option(opt),
                    t=options.get_property_doc(opt),
                    d=getattr(options, opt),
                )
            )
            self.assertEqual(options.get_default_value(opt), getattr(options, opt))

    # -------------------------------------------------------------------------
    def test_yaml_options(self):
        """Test fb_tools.cfg_options.yaml for options on outout a YAML configuration.."""
        LOG.info(self.get_method_doc())

        import fb_tools.cfg_options.yaml

        LOG.debug(
            "Version of fb_tools.cfg_options.yaml: {!r}.".format(
                fb_tools.cfg_options.yaml.__version__
            )
        )

        options = fb_tools.cfg_options.yaml.ConfigOptionsYaml()

        LOG.debug("ConfigOptionsYaml %%r: {!r}".format(options))
        LOG.debug("ConfigOptionsYaml %%s: {}".format(options))

        for opt in (
            "allow_unicode",
            "canonical",
            "explicit_end",
            "explicit_start",
            "flow_style",
            "indent",
            "line_break",
            "style",
            "width",
        ):
            LOG.debug(
                "Option {o!r}: {t} ({d!r})".format(
                    o=options.argparse_option(opt),
                    t=options.get_property_doc(opt),
                    d=getattr(options, opt),
                )
            )
            self.assertEqual(options.get_default_value(opt), getattr(options, opt))

        LOG.debug("Setting 'indent' to 8 characters ...")
        options.indent = 8
        LOG.debug("ConfigOptionsYaml %%r: {!r}".format(options))

        bad_values = (-1, 200, "bla")
        for val in bad_values:
            LOG.debug(f"Setting 'indent' to {val!r} ...")
            with self.assertRaises((TypeError, ValueError)) as cm:
                options.indent = val
            e = cm.exception
            LOG.debug("{cls} raised: {e}".format(cls=e.__class__.__name__, e=e))

        LOG.debug("Setting 'style' to 'blub' ...")
        with self.assertRaises((TypeError, ValueError)) as cm:
            options.style = "blub"
        e = cm.exception
        LOG.debug("{cls} raised: {e}".format(cls=e.__class__.__name__, e=e))


# =============================================================================
if __name__ == "__main__":

    verbose = get_arg_verbose()
    if verbose is None:
        verbose = 0
    init_root_logger(verbose)

    LOG.info("Starting tests ...")

    suite = unittest.TestSuite()

    suite.addTest(TestConfigOptionClasses("test_import_base", verbose))
    suite.addTest(TestConfigOptionClasses("test_dump_options", verbose))
    suite.addTest(TestConfigOptionClasses("test_hjson_options", verbose))
    suite.addTest(TestConfigOptionClasses("test_inifile_options", verbose))
    suite.addTest(TestConfigOptionClasses("test_json_options", verbose))
    suite.addTest(TestConfigOptionClasses("test_toml_options", verbose))
    suite.addTest(TestConfigOptionClasses("test_yaml_options", verbose))

    runner = unittest.TextTestRunner(verbosity=verbose)

    result = runner.run(suite)


# =============================================================================

# vim: tabstop=4 expandtab shiftwidth=4 softtabstop=4 list
