#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
@summary: Test script (and module) for unit tests on descriptor classes.

@author: Frank Brehm
@contact: frank@brehm-online.com
@copyright: © 2018 - 2026 Frank Brehm, Berlin
@license: LGPL3
"""

import logging
import os
import re
import sys
from ipaddress import ip_address
from ipaddress import ip_network
from pathlib import Path
from pathlib import PurePath
from pathlib import PureWindowsPath

try:
    import unittest2 as unittest
except ImportError:
    import unittest

try:
    from semver import Version
except ImportError:
    from semver import VersionInfo as Version

libdir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src"))
sys.path.insert(0, libdir)

# from fb_tools.common import pp

from general import FbToolsTestcase, get_arg_verbose, init_root_logger

LOG = logging.getLogger("test_descriptors")


# =============================================================================
class TestDescriptors(FbToolsTestcase):
    """Testcase for unit tests on module fb_tools.descriptors and its descriptor classes."""

    # -------------------------------------------------------------------------
    def setUp(self):
        """Execute this on setting up before calling each particular test method."""
        if self.verbose >= 1:
            print()
            print()

    # -------------------------------------------------------------------------
    def tearDown(self):
        """Tear down routine for calling each particular test method."""
        # LOG.debug("Current loaded modules:\n" + pp(sys.modules))
        pass

    # -------------------------------------------------------------------------
    def test_import(self):
        """Test import of fb_tools.descriptors."""
        LOG.info(self.get_method_doc())

        import fb_tools.descriptors

        LOG.debug("Version of fb_tools.descriptors: {!r}".format(fb_tools.descriptors.__version__))

    # -------------------------------------------------------------------------
    def test_boolean_descriptor(self):
        """Test object with a BooleanDescriptor."""
        LOG.info(self.get_method_doc())

        from fb_tools.descriptors import BooleanDescriptor

        LOG.debug("Testing an BooleanDescriptor.")

        class TestClass:

            test_bool = BooleanDescriptor(name="test_bool")

            def __init__(myself):
                """Init TestClass."""
                myself.test_bool = False

        test_obj = TestClass()

        LOG.debug(f"test_obj.test_bool: {test_obj.test_bool!r}")
        self.assertEqual(test_obj.test_bool, False)
        self.assertFalse(test_obj.test_bool)

        if self.verbose > 1:
            print()
        LOG.debug("Test setting to None.")
        with self.assertRaises((TypeError, ValueError)) as cm:
            test_obj.test_bool = None
        e = cm.exception
        LOG.debug("{cls} raised: {e}".format(cls=e.__class__.__name__, e=e))

        LOG.debug("Testing an BooleanDescriptor, which may be set to None.")

        class TestClassWithNone:

            test_bool = BooleanDescriptor(name="test_bool", maybe_none=True)

            def __init__(myself):
                """Init TestClassWithNone."""
                myself.test_bool = None

        test_obj_none = TestClassWithNone()
        LOG.debug(f"test_obj_none.test_bool: {test_obj_none.test_bool!r}")
        self.assertIsNone(test_obj_none.test_bool)

        if self.verbose > 1:
            print()
        LOG.debug("Testing a readonly BooleanDescriptor.")

        class TestClassReadonlyDescriptor:

            test_bool = BooleanDescriptor(
                name="test_bool",
                default_value=False,
                readonly=True,
            )

            def __init__(myself):
                """Init TestClassReadonlyDescriptor."""
                myself._test_bool = True

        test_obj_ro = TestClassReadonlyDescriptor()
        LOG.debug(f"test_obj_ro.test_bool: {test_obj_ro.test_bool!r}")
        self.assertTrue(test_obj_ro.test_bool)

        with self.assertRaises((TypeError, ValueError, AttributeError)) as cm:
            test_obj_ro.test_bool = False
        e = cm.exception
        LOG.debug("{cls} raised: {e}".format(cls=e.__class__.__name__, e=e))

        if self.verbose > 1:
            print()
        LOG.debug("Test setting true values ...")
        true_values = (True, 1, 1.0, -1, "yes", "YES", "Yes", "y", "true", "True", "On", "Uhu")

        for value in true_values:
            LOG.debug(f"Test setting to {value!r} ...")
            test_obj.test_bool = value
            LOG.debug(f"test_obj.test_bool: {test_obj.test_bool!r}")
            self.assertTrue(test_obj.test_bool)

        if self.verbose > 1:
            print()
        LOG.debug("Test setting false values ...")
        true_values = (False, 0, 0.0, "no", "NO", "No", "n", "false", "False", "Off")

        for value in true_values:
            LOG.debug(f"Test setting to {value!r} ...")
            test_obj.test_bool = value
            LOG.debug(f"test_obj.test_bool: {test_obj.test_bool!r}")
            self.assertFalse(test_obj.test_bool)

    # -------------------------------------------------------------------------
    def test_integer_descriptor(self):
        """Test object with a IntegerDescriptor."""
        LOG.info(self.get_method_doc())

        from fb_tools.descriptors import IntegerDescriptor

        LOG.debug("Testing an IntegerDescriptor.")

        class TestClass:

            test_int = IntegerDescriptor(name="test_int")

            def __init__(myself):
                """Init TestClass."""
                myself.test_int = 1

        test_obj = TestClass()

        LOG.debug(f"test_obj.test_int: {test_obj.test_int!r}")
        self.assertEqual(test_obj.test_int, 1)

        LOG.debug("Test setting test_obj.test_int ...")
        test_obj.test_int = 2
        LOG.debug(f"test_obj.test_int: {test_obj.test_int!r}")
        self.assertEqual(test_obj.test_int, 2)

        if self.verbose > 1:
            print()
        LOG.debug("Test wrong values for IntegerDescriptor ...")
        wrong_values = (None, "bla", print, [])
        for wrong_value in wrong_values:
            LOG.debug(f"Testing wrong value {wrong_value!r} ...")
            with self.assertRaises((TypeError, ValueError)) as cm:
                test_obj.test_int = wrong_value
            e = cm.exception
            LOG.debug("{cls} raised: {e}".format(cls=e.__class__.__name__, e=e))

        if self.verbose > 1:
            print()
        LOG.debug("Testing an IntegerDescriptor, which may be set to None.")

        class TestClass1:

            test_int = IntegerDescriptor(name="test_int", maybe_none=True)

            def __init__(myself):
                """Init TestClass1."""
                myself.test_int = None

        test_obj1 = TestClass1()

        LOG.debug(f"test_obj1.test_int: {test_obj1.test_int!r}")
        self.assertIsNone(test_obj1.test_int)

        test_obj1.test_int = 1
        LOG.debug(f"test_obj1.test_int: {test_obj1.test_int!r}")
        self.assertEqual(test_obj1.test_int, 1)

        test_obj1.test_int = None
        LOG.debug(f"test_obj1.test_int: {test_obj1.test_int!r}")
        self.assertIsNone(test_obj1.test_int)

        if self.verbose > 1:
            print()
        LOG.debug("Testing an IntegerDescriptor with limits for its value.")

        LOG.debug("Testing an IntegerDescriptor with wrong set limits.")
        with self.assertRaises((TypeError, ValueError)) as cm:

            class TestClass2:

                test_int = IntegerDescriptor(name="test_int", lower_limit="bla")

                def __init__(myself):
                    """Init TestClass2."""
                    myself.test_int = 1

        e = cm.exception
        LOG.debug("{cls} raised: {e}".format(cls=e.__class__.__name__, e=e))

        with self.assertRaises((TypeError, ValueError)) as cm:

            class TestClass3:

                test_int = IntegerDescriptor(name="test_int", upper_limit={})

                def __init__(myself):
                    """Init TestClass3."""
                    myself.test_int = 1

        e = cm.exception
        LOG.debug("{cls} raised: {e}".format(cls=e.__class__.__name__, e=e))

        with self.assertRaises((TypeError, ValueError)) as cm:

            class TestClass4:

                test_int = IntegerDescriptor(name="test_int", lower_limit=10, upper_limit=5)

                def __init__(myself):
                    """Init TestClass4."""
                    myself.test_int = 1

        e = cm.exception
        LOG.debug("{cls} raised: {e}".format(cls=e.__class__.__name__, e=e))

        class TestClass5:

            test_int = IntegerDescriptor(
                name="test_int",
                lower_limit=1,
                upper_limit=5,
                default_value=1,
            )

            def __init__(myself):
                """Init TestClass2."""
                myself.test_int = 3

        test_obj5 = TestClass5()
        LOG.debug(f"test_obj5.test_int: {test_obj5.test_int}")
        self.assertEqual(test_obj5.test_int, 3)

        test_obj5.test_int = 1
        LOG.debug(f"test_obj5.test_int: {test_obj5.test_int}")
        self.assertEqual(test_obj5.test_int, 1)
        test_obj5.test_int = 5
        LOG.debug(f"test_obj5.test_int: {test_obj5.test_int}")
        self.assertEqual(test_obj5.test_int, 5)

        wrong_values = (0, 6)
        for wrong_value in wrong_values:
            LOG.debug(f"Testing wrong value {wrong_value!r} ...")
            with self.assertRaises((TypeError, ValueError)) as cm:
                test_obj5.test_int = wrong_value
            e = cm.exception
            LOG.debug("{cls} raised: {e}".format(cls=e.__class__.__name__, e=e))

        if self.verbose > 1:
            print()
        LOG.debug("Testing an IntegerDescriptor with a block size.")

        class TestClass6:

            test_int = IntegerDescriptor(
                name="test_int",
                maybe_none=True,
                blocksize=1024,
                default_value=None,
            )

            def __init__(myself):
                """Init TestClass2."""
                myself.test_int = None

        test_obj = TestClass6()
        LOG.debug(f"test_obj.test_int: {test_obj.test_int}")

        LOG.debug("Test setting test_obj.test_int to 5120 ...")
        test_obj.test_int = 5120
        LOG.debug(f"test_obj.test_int: {test_obj.test_int}")
        self.assertEqual(test_obj.test_int, 5120)

        LOG.debug("Test setting test_obj.test_int to 5000 ...")
        with self.assertRaises((TypeError, ValueError)) as cm:
            test_obj.test_int = 5000
        e = cm.exception
        LOG.debug("{cls} raised: {e}".format(cls=e.__class__.__name__, e=e))

    # -------------------------------------------------------------------------
    def test_float_descriptor(self):
        """Test object with a FloatDescriptor."""
        LOG.info(self.get_method_doc())

        from fb_tools.descriptors import FloatDescriptor

        LOG.debug("Testing an FloatDescriptor.")

        class TestClass:

            test_float = FloatDescriptor(name="test_float")

            def __init__(myself):
                """Init TestClass."""
                myself.test_float = 1

        test_obj = TestClass()

        LOG.debug(f"test_obj.test_float: {test_obj.test_float!r}")
        self.assertEqual(test_obj.test_float, 1.0)
        self.assertIsInstance(test_obj.test_float, float)

        LOG.debug("Test setting test_obj.test_float ...")
        test_obj.test_float = 1.5
        LOG.debug(f"test_obj.test_float: {test_obj.test_float!r}")
        self.assertEqual(test_obj.test_float, 1.5)

        if self.verbose > 1:
            print()
        LOG.debug("Test wrong values for FloatDescriptor ...")
        wrong_values = (None, "blub", print, [], {"Uhu": "Banane"})
        for wrong_value in wrong_values:
            LOG.debug(f"Testing wrong value {wrong_value!r} ...")
            with self.assertRaises((TypeError, ValueError)) as cm:
                test_obj.test_float = wrong_value
            e = cm.exception
            LOG.debug("{cls} raised: {e}".format(cls=e.__class__.__name__, e=e))

        if self.verbose > 1:
            print()
        LOG.debug("Testing an FloatDescriptor, which may be set to None.")

        class TestClass1:

            test_float = FloatDescriptor(name="test_float", maybe_none=True)

            def __init__(myself):
                """Init TestClass1."""
                myself.test_float = None

        test_obj1 = TestClass1()

        LOG.debug(f"test_obj1.test_float: {test_obj1.test_float!r}")
        self.assertIsNone(test_obj1.test_float)

        test_obj1.test_float = 1
        LOG.debug(f"test_obj1.test_float: {test_obj1.test_float!r}")
        self.assertEqual(test_obj1.test_float, 1)

        test_obj1.test_float = None
        LOG.debug(f"test_obj1.test_float: {test_obj1.test_float!r}")
        self.assertIsNone(test_obj1.test_float)

        if self.verbose > 1:
            print()

        LOG.debug("Testing an FloatDescriptor with wrong set limits.")
        with self.assertRaises((TypeError, ValueError)) as cm:

            class TestClass2:

                test_float = FloatDescriptor(name="test_float", default_value=1, lower_limit="bla")

                def __init__(myself):
                    """Init TestClass2."""
                    myself.test_int = 1

        e = cm.exception
        LOG.debug("{cls} raised: {e}".format(cls=e.__class__.__name__, e=e))

        if self.verbose > 1:
            print()
        LOG.debug("Testing an FloatDescriptor with included limits for its value.")

        lower_limit = 1.0
        upper_limit = 9.0

        values = (
            {"val": -5000, "incl": False, "excl": False},
            {"val": 0, "incl": False, "excl": False},
            {"val": 0.999, "incl": False, "excl": False},
            {"val": 1, "incl": True, "excl": False},
            {"val": 1.001, "incl": True, "excl": True},
            {"val": 4.995, "incl": True, "excl": True},
            {"val": 8.999, "incl": True, "excl": True},
            {"val": 9, "incl": True, "excl": False},
            {"val": 9.00001, "incl": False, "excl": False},
            {"val": 999, "incl": False, "excl": False},
        )

        class TestClassIncl:

            test_float = FloatDescriptor(
                name="test_float",
                lower_limit=lower_limit,
                include_lower_limit=True,
                upper_limit=upper_limit,
                include_upper_limit=True,
                default_value=3,
            )

            def __init__(myself):
                """Init TestClassIncl."""
                myself.test_float = 5

        class TestClassExcl:

            test_float = FloatDescriptor(
                name="test_float",
                lower_limit=lower_limit,
                include_lower_limit=False,
                upper_limit=upper_limit,
                include_upper_limit=False,
                default_value=3,
            )

            def __init__(myself):
                """Init TestClassExcl."""
                myself.test_float = 5

        test_obj_incl = TestClassIncl()
        test_obj_excl = TestClassExcl()

        for test_data in values:
            value = test_data["val"]

            if test_data["incl"]:
                LOG.debug(f"Testing (included_limits) good value {value!r}.")
                test_obj_incl.test_float = value
                LOG.debug(f"test_obj_incl.test_float: {test_obj_incl.test_float!r}")
                self.assertEqual(test_obj_incl.test_float, float(value))
                self.assertIsInstance(test_obj_incl.test_float, float)
            else:
                LOG.debug(f"Testing (included_limits) bad value {value!r}.")
                with self.assertRaises((TypeError, ValueError)) as cm:
                    test_obj_incl.test_float = value
                e = cm.exception
                LOG.debug("{cls} raised: {e}".format(cls=e.__class__.__name__, e=e))

            if test_data["excl"]:
                LOG.debug(f"Testing (excluded_limits) good value {value!r}.")
                test_obj_excl.test_float = value
                LOG.debug(f"test_obj_excl.test_float: {test_obj_excl.test_float!r}")
                self.assertEqual(test_obj_excl.test_float, float(value))
                self.assertIsInstance(test_obj_excl.test_float, float)
            else:
                LOG.debug(f"Testing (excluded_limits) bad value {value!r}.")
                with self.assertRaises((TypeError, ValueError)) as cm:
                    test_obj_excl.test_float = value
                e = cm.exception
                LOG.debug("{cls} raised: {e}".format(cls=e.__class__.__name__, e=e))

    # -------------------------------------------------------------------------
    def test_path_descriptor(self):
        """Test object with a PathDescriptor."""
        LOG.info(self.get_method_doc())

        from fb_tools.descriptors import PathDescriptor

        windows_path = PureWindowsPath("C:\\Windows")

        LOG.debug("Testing a PathDescriptor.")

        class TestClass:

            test_path = PathDescriptor(name="test_path")

            def __init__(myself):
                """Init TestClass."""
                myself.test_path = str(self.testsdir_rel)

        test_obj = TestClass()

        test_data = (
            self.testsdir_rel,
            self.testsdir_abs,
            str(self.testsdir_rel),
            PurePath(str(__file__)),
        )

        for path in test_data:
            LOG.debug(f"Testing {path!r} ...")
            test_obj.test_path = path

            LOG.debug(f"test_obj.test_path: {test_obj.test_path!r}")
            self.assertEqual(str(test_obj.test_path), str(path))
            self.assertIsInstance(test_obj.test_path, PurePath)

        LOG.debug(f"Test assign a Windows path {windows_path!r} ...")
        test_obj.test_path = windows_path
        LOG.debug(f"test_obj.test_path: {test_obj.test_path!r}")
        self.assertEqual(str(test_obj.test_path), str(windows_path))
        self.assertIsInstance(test_obj.test_path, PurePath)

        if self.verbose > 1:
            print()
        LOG.debug("Test wrong values for PathDescriptor ...")
        wrong_values = (None, print, ["blub"], {"Uhu": "Banane"})
        for wrong_value in wrong_values:
            LOG.debug(f"Testing wrong value {wrong_value!r} ...")
            with self.assertRaises((TypeError, ValueError)) as cm:
                test_obj.test_path = wrong_value
            e = cm.exception
            LOG.debug("{cls} raised: {e}".format(cls=e.__class__.__name__, e=e))

        if self.verbose > 1:
            print()
        LOG.debug(f"Test relative path {self.testsdir_rel}, if a absolute one is demanded ...")

        class TestClass1:

            test_path = PathDescriptor(name="test_path", must_absolute=True, default_value="/tmp")

            def __init__(myself):
                """Init TestClass."""
                myself.test_path = __file__

        test_obj1 = TestClass1()

        with self.assertRaises((TypeError, ValueError)) as cm:
            test_obj1.test_path = self.testsdir_rel
        e = cm.exception
        LOG.debug("{cls} raised: {e}".format(cls=e.__class__.__name__, e=e))

        if self.verbose > 1:
            print()
        LOG.debug("Testing a PathDescriptor, which may not be None ...")

        with self.assertRaises((TypeError, ValueError)) as cm:

            class TestClass2:

                test_path = PathDescriptor(name="test_path", maybe_none=False)

                def __init__(myself):
                    """Init TestClass2."""
                    myself.test_path = None

            test_obj2 = TestClass2()
            LOG.debug(f"test_obj.test_path: {test_obj2.test_path!r}")

        e = cm.exception
        LOG.debug("{cls} raised: {e}".format(cls=e.__class__.__name__, e=e))

        if self.verbose > 1:
            print()
        LOG.debug("Testing a PathDescriptor for only PosixPaths ...")

        class TestClass3:

            test_path = PathDescriptor(name="test_path", maybe_none=True, posix=True)

            def __init__(myself):
                """Init TestClass2."""
                myself.test_path = None

        test_obj3 = TestClass3()
        LOG.debug(f"Test assign a Windows path {windows_path!r} ...")
        with self.assertRaises((TypeError, ValueError)) as cm:
            test_obj3.test_path = windows_path
        e = cm.exception
        LOG.debug("{cls} raised: {e}".format(cls=e.__class__.__name__, e=e))

        if self.verbose > 1:
            print()
        test_nonexisting = self.testsdir_rel / "non-existing-file.txt"
        test_file = self.testsdir_rel / "general.py"
        test_dir = self.testsdir_rel / "test-multiconfig"
        test_symlink = self.testsdir_rel / "do_sleep"

        class TestClassFile:

            test_path = PathDescriptor(
                name="test_path",
                maybe_none=True,
                must_exists=True,
                filetype="file",
                default_value=None,
            )

            def __init__(myself):
                """Init TestClass."""
                myself.test_path = None

        test_obj_file = TestClassFile()

        LOG.debug(f"test_obj_file.test_path: {test_obj_file.test_path!r}")

        LOG.debug(f"Testing for a existing path {str(test_file)!r} ...")
        test_obj_file.test_path = test_file
        LOG.debug(f"test_obj_file.test_path: {test_obj_file.test_path!r}")

        LOG.debug(f"Testing for a non existing path {str(test_nonexisting)!r} ...")
        with self.assertRaises((TypeError, ValueError)) as cm:
            test_obj_file.test_path = test_nonexisting
        e = cm.exception
        LOG.debug("{cls} raised: {e}".format(cls=e.__class__.__name__, e=e))

        LOG.debug(f"Testing for a non regular file {str(test_dir)!r} ...")
        with self.assertRaises((TypeError, ValueError)) as cm:
            test_obj_file.test_path = test_dir
        e = cm.exception
        LOG.debug("{cls} raised: {e}".format(cls=e.__class__.__name__, e=e))

        class TestClassSymlink:

            test_path = PathDescriptor(
                name="test_path",
                maybe_none=True,
                must_exists=True,
                filetype="symlink",
                default_value=None,
            )

            def __init__(myself):
                """Init TestClass."""
                myself.test_path = None

        test_obj_file = TestClassSymlink()

        LOG.debug(f"Testing for a existing symlink {str(test_symlink)!r} ...")
        test_obj_file.test_path = test_symlink
        LOG.debug(f"test_obj_file.test_path: {test_obj_file.test_path!r}")

        LOG.debug(f"Testing for a non existing symlink {str(test_file)!r} ...")
        with self.assertRaises((TypeError, ValueError)) as cm:
            test_obj_file.test_path = test_file
        e = cm.exception
        LOG.debug("{cls} raised: {e}".format(cls=e.__class__.__name__, e=e))

        class TestClassDir:

            test_path = PathDescriptor(
                name="test_path",
                maybe_none=True,
                must_exists=True,
                filetype="dir",
                default_value=None,
            )

            def __init__(myself):
                """Init TestClass."""
                myself.test_path = None

        test_obj_file = TestClassDir()

        LOG.debug(f"Testing for a existing directory {str(test_dir)!r} ...")
        test_obj_file.test_path = test_dir
        LOG.debug(f"test_obj_file.test_path: {test_obj_file.test_path!r}")

        LOG.debug(f"Testing for a non existing directory {str(test_file)!r} ...")
        with self.assertRaises((TypeError, ValueError)) as cm:
            test_obj_file.test_path = test_file
        e = cm.exception
        LOG.debug("{cls} raised: {e}".format(cls=e.__class__.__name__, e=e))

        etc_passwd = Path("/etc/passwd")
        etc_shadow = Path("/etc/shadow")
        if self.verbose > 1:
            print()
        if os.geteuid():
            LOG.debug("Testing a PathDescriptor on unreadable and unwriteable paths...")

            class TestClassReadable:

                test_path = PathDescriptor(
                    name="test_path", maybe_none=True, readable=True, default_value=None
                )

                def __init__(myself):
                    """Init TestClassReadable."""
                    myself.test_path = None

            class TestClassWriteable:

                test_path = PathDescriptor(
                    name="test_path", maybe_none=True, writeable=True, default_value=None
                )

                def __init__(myself):
                    """Init TestClassWriteable."""
                    myself.test_path = None

            if etc_shadow.exists():
                test_obj = TestClassReadable()
                with self.assertRaises(PermissionError) as cm:
                    test_obj.test_path = etc_shadow
                e = cm.exception
                LOG.debug("{cls} raised: {e}".format(cls=e.__class__.__name__, e=e))

            if etc_passwd.exists():
                test_obj = TestClassWriteable()
                with self.assertRaises(PermissionError) as cm:
                    test_obj.test_path = etc_passwd
                e = cm.exception
                LOG.debug("{cls} raised: {e}".format(cls=e.__class__.__name__, e=e))
        else:
            LOG.debug("Cannot test readable/writeable path tests as root.")

    # -------------------------------------------------------------------------
    def test_string_descriptor(self):
        """Test object with a StringDescriptor."""
        LOG.info(self.get_method_doc())

        from fb_tools.descriptors import StringDescriptor

        used_encoding = "windows-1252"
        test_str_00 = "Uhu Banane"
        test_str_01 = "Bla blub"
        test_str_03 = "Schöner scheißen!"
        test_bytes_03 = test_str_03.encode(encoding=used_encoding)

        class TestClass:

            test_string = StringDescriptor(name="test_string", encoding=used_encoding)

            def __init__(myself):
                """Init StringDescriptor."""
                myself.test_string = test_str_00

        test_obj = TestClass()

        LOG.debug(f"test_obj.test_string: {test_obj.test_string!r}")
        self.assertIsInstance(test_obj.test_string, str)
        self.assertEqual(test_obj.test_string, test_str_00)

        LOG.debug("Test setting test_obj.test_string ...")
        test_obj.test_string = test_str_01
        LOG.debug(f"test_obj.test_string: {test_obj.test_string!r}")
        self.assertEqual(test_obj.test_string, test_str_01)

        LOG.debug(f"Test setting test_obj.test_string to a bytes object {test_bytes_03!r}")
        test_obj.test_string = test_bytes_03
        LOG.debug(f"test_obj.test_string: {test_obj.test_string!r}")
        self.assertEqual(test_obj.test_string, test_str_03)

        if self.verbose > 1:
            print()
        LOG.debug("Testing a lowcase and upcase StringDescriptor at the same time.")
        with self.assertRaises((TypeError, ValueError)) as cm:

            class TestClass01:

                test_string = StringDescriptor(
                    name="test_string",
                    lowcase=True,
                    upcase=True,
                )

                def __init__(myself):
                    """Init TestClass01."""
                    myself.test_string = test_str_00

        e = cm.exception
        LOG.debug("{cls} raised: {e}".format(cls=e.__class__.__name__, e=e))

        if self.verbose > 1:
            print()
        LOG.debug("Testing lowcase StringDescriptors ...")
        lc_data = (
            ("ABC", "abc"),
            ("Abc", "abc"),
            ("A1", "a1"),
            ("ÄÖÜß", "äöüß"),
        )

        class TestClass02:

            test_string = StringDescriptor(name="test_string", lowcase=True)

            def __init__(myself):
                """Init TestClass02."""
                myself.test_string = ""

        test_obj02 = TestClass02()

        for pair in lc_data:
            src_value = pair[0]
            exp_value = pair[1]

            LOG.debug(f"Testing {src_value!r} => {exp_value!r}.")
            test_obj02.test_string = src_value
            LOG.debug(f"test_obj02.test_string: {test_obj02.test_string!r}")
            self.assertEqual(test_obj02.test_string, test_obj02.test_string)

        if self.verbose > 1:
            print()
        LOG.debug("Testing choices with StringDescriptors ...")

        choices = ("one", "two", "three")

        class TestClass03:

            test_string = StringDescriptor(
                name="test_string", lowcase=True, choices=choices, default_value="one"
            )

            def __init__(myself):
                """Init TestClass03."""
                myself.test_string = "two"

        test_obj03 = TestClass03()

        LOG.debug(f"test_obj03.test_string: {test_obj03.test_string!r}")
        self.assertEqual(test_obj03.test_string, "two")

        test_obj03.test_string = "three"
        LOG.debug(f"test_obj03.test_string: {test_obj03.test_string!r}")
        self.assertEqual(test_obj03.test_string, "three")

        with self.assertRaises((TypeError, ValueError)) as cm:
            test_obj03.test_string = "four"
        e = cm.exception
        LOG.debug("{cls} raised: {e}".format(cls=e.__class__.__name__, e=e))

        if self.verbose > 1:
            print()
        LOG.debug("Testing re patterns with StringDescriptors ...")

        pat = re.compile(r"abc", re.IGNORECASE)
        good_values = ("abc", "ABC", "123abc", "aAbCde")
        bad_values = ("a b c", "bla")

        class TestClassRe:

            test_string = StringDescriptor(
                name="test_string",
                re_pattern=pat,
                maybe_none=True,
                default_value=None,
            )

            def __init__(myself):
                """Init TestClass03."""
                myself.test_string = None

        test_obj = TestClassRe()
        LOG.debug(f"test_obj.test_string: {test_obj.test_string!r}")

        for val in good_values:
            LOG.debug(f"Testing good value {val!r}.")
            test_obj.test_string = val
            LOG.debug(f"test_obj.test_string: {test_obj.test_string!r}")

        for val in bad_values:
            LOG.debug(f"Testing bad value {val!r}.")
            with self.assertRaises((TypeError, ValueError)) as cm:
                test_obj.test_string = val
            e = cm.exception
            LOG.debug("{cls} raised: {e}".format(cls=e.__class__.__name__, e=e))

    # -------------------------------------------------------------------------
    def test_string_array_descriptor(self):
        """Test object with a StringArrayDescriptor."""
        LOG.info(self.get_method_doc())

        from fb_tools import FrozenStringArray
        from fb_tools import StringArray
        from fb_tools.descriptors import StringArrayDescriptor

        used_encoding = "windows-1252"
        test_str_00 = "Uhu Banane"
        test_str_01 = "Bla blub"
        test_str_03 = "Schöner scheißen!"
        test_bytes_03 = test_str_03.encode(encoding=used_encoding)

        class TestClass01:

            test_array = StringArrayDescriptor(name="test_array", encoding=used_encoding)

            def __init__(myself):
                """Init StringArrayDescriptor."""
                myself.test_array = [test_str_00]

        test_obj01 = TestClass01()

        LOG.debug(f"test_obj01.test_array: {test_obj01.test_array!r}")
        self.assertIsInstance(test_obj01.test_array, (FrozenStringArray, StringArray))
        self.assertEqual(test_obj01.test_array.list(), [test_str_00])

        LOG.debug("Test appending item to test_obj01.test_array ...")
        test_obj01.test_array.append(test_str_01)
        LOG.debug(f"test_obj01.test_array: {test_obj01.test_array!r}")
        self.assertEqual(test_obj01.test_array.list(), [test_str_00, test_str_01])
        test_obj01.test_array.append(test_bytes_03)
        LOG.debug(f"test_obj01.test_array: {test_obj01.test_array!r}")
        self.assertEqual(test_obj01.test_array.list(), [test_str_00, test_str_01, test_str_03])

        if self.verbose > 1:
            print()
        LOG.debug("Testing a readonly StringArrayDescriptor ...")

        test_list = ["a", "b", "C"]

        class TestClassRo:

            test_array = StringArrayDescriptor(
                name="test_array",
                readonly=True,
                default_value=test_list,
            )

            def __init__(myself):
                """Init StringArrayDescriptor."""
                pass

        test_obj_ro = TestClassRo()
        LOG.debug(f"test_obj_ro.test_array: {test_obj_ro.test_array!r}")

        LOG.debug("Test appending item to test_obj_ro.test_array ...")
        with self.assertRaises(AttributeError) as cm:
            test_obj_ro.test_array.append(test_str_01)
        e = cm.exception
        LOG.debug("{cls} raised: {e}".format(cls=e.__class__.__name__, e=e))

    # -------------------------------------------------------------------------
    def test_version_descriptor(self):
        """Test object with a VersionDescriptor."""
        LOG.info(self.get_method_doc())

        from fb_tools.descriptors import VersionDescriptor

        LOG.debug("Testing an VersionDescriptor.")

        version01 = "1.2.3"
        version02 = "3.4.5-pre.2+build.4"

        class TestClass01:

            test_version = VersionDescriptor(name="test_version")

            def __init__(myself):
                """Init TestClass01."""
                myself.test_version = version01

        test_obj = TestClass01()

        LOG.debug(f"test_obj.test_version: {test_obj.test_version!r}")
        self.assertEqual(str(test_obj.test_version), version01)
        self.assertIsInstance(test_obj.test_version, Version)

        LOG.debug("Test setting test_obj.test_version ...")
        test_obj.test_version = version02
        LOG.debug(f"test_obj.test_version: {test_obj.test_version!r}")
        self.assertEqual(str(test_obj.test_version), version02)

    # -------------------------------------------------------------------------
    def test_encoding_descriptors(self):
        """Test object with a EncodingDescriptor."""
        LOG.info(self.get_method_doc())

        from fb_tools.descriptors import EncodingDescriptor
        from fb_tools import DEFAULT_ENCODING

        LOG.debug("Testing an EncodingDescriptor.")

        class TestClass01:

            test_encoding = EncodingDescriptor(name="test_encoding")

            def __init__(myself):
                """Init TestClass01."""
                pass

        test_obj = TestClass01()

        LOG.debug(f"test_obj.test_encoding default: {test_obj.test_encoding!r}")
        self.assertEqual(test_obj.test_encoding, DEFAULT_ENCODING)
        self.assertIsInstance(test_obj.test_encoding, str)

        LOG.debug("Testing assigning a valid encoding 'latin1' => 'iso8859-1'.")
        test_obj.test_encoding = "latin1"
        LOG.debug(f"test_obj.test_encoding: {test_obj.test_encoding!r}")
        self.assertEqual(test_obj.test_encoding, "iso8859-1")

        if self.verbose > 1:
            print()
        LOG.debug("Testing invalid value for a EncodingDescriptor ...")
        with self.assertRaises(LookupError) as cm:
            test_obj.test_encoding = "Uhu-Banane"
        e = cm.exception
        LOG.debug("{cls} raised: {e}".format(cls=e.__class__.__name__, e=e))

    # -------------------------------------------------------------------------
    def test_datetime_descriptors(self):
        """Test object with a DatetimeDescriptor."""
        LOG.info(self.get_method_doc())

        import datetime
        from fb_tools.descriptors import DatetimeDescriptor
        # from datetime import UTC
        # from datetime import datetime

        LOG.debug("Testing a DatetimeDescriptor.")

        class TestClass01:

            test_datetime = DatetimeDescriptor(
                name="test_datetime", maybe_none=True, default_value=None
            )

            def __init__(myself):
                """Init TestClass01."""
                pass

        test_obj = TestClass01()

        LOG.debug(f"test_obj.test_datetime default: {test_obj.test_datetime!r}")
        self.assertIsNone(test_obj.test_datetime)

        good_values = [
            datetime.datetime.now(),
            datetime.datetime.fromtimestamp(0, datetime.timezone.utc),
            0,
            0.0,
            1796810594,
            1796810594.123456,
            -1700000000,
            "2011-11-04",
            "2011-11-04T00:05:23",
            b"2011-11-04 00:05:23.283",
            b"2011-11-04 00:05:23.283+01:00",
            (2011, 11, 4),
            (2011, 11, 4, 0, 5, 23),
            (2011, 11, 4, 0, 5, 23, 283000),
            datetime.date.today(),
        ]
        if sys.version_info[0] > 3 or (sys.version_info[0] == 3 and sys.version_info[1] >= 11):
            good_values.insert(8, "20111104")
            good_values.insert(9, "2011-11-04T00:05:23Z")
            good_values.insert(10, "20111104T000523")
            good_values.insert(11, "2011-W01-2T00:05:23.283")

        for dt in good_values:
            LOG.debug(f"Testing DatetimeDescriptor with value {dt!r} ...")
            test_obj.test_datetime = dt
            LOG.debug(f"test_obj.test_datetime: {test_obj.test_datetime!r}")

        if self.verbose > 1:
            print()
        bad_values = (
            "Bla",
            (2011, 11),
            (2011, 31, 4, 0, 5, 23),
            ip_address("0.0.0.0"),
        )

        for val in bad_values:
            LOG.debug(f"Testing DatetimeDescriptor with value {val!r} ...")
            with self.assertRaises((ValueError, TypeError)) as cm:
                test_obj.test_datetime = val
                LOG.debug(f"test_obj.test_datetime: {test_obj.test_datetime!r}")
            e = cm.exception
            LOG.debug("{cls} raised: {e}".format(cls=e.__class__.__name__, e=e))

    # -------------------------------------------------------------------------
    def test_address_descriptors(self):
        """Test object with a AddressDescriptor."""
        LOG.info(self.get_method_doc())

        from fb_tools.descriptors import AddressDescriptor
        from datetime import datetime

        LOG.debug("Testing an AddressDescriptor.")

        class TestClass01:

            test_address = AddressDescriptor(
                name="test_address", maybe_none=True, default_value=None
            )

            def __init__(myself):
                """Init AddressDescriptor."""
                pass

        test_obj = TestClass01()

        LOG.debug(f"test_obj.test_address default: {test_obj.test_address!r}")
        self.assertIsNone(test_obj.test_address)

        good_values = (
            ("127.0.0.1", ip_address("127.0.0.1")),
            ("localhost", "localhost"),
            ("LocalHost", "localhost"),
            ("1.2.3.4", ip_address("1.2.3.4")),
            (ip_address("5.6.7.8"), ip_address("5.6.7.8")),
            ("fddc:d30b:7e5:0:4a2e:c:c565:a92b", ip_address("fddc:d30b:7e5:0:4a2e:c:c565:a92b")),
            ("www.uhu-banane.de", "www.uhu-banane.de"),
            ("  www.uhu-banane.de  ", "www.uhu-banane.de"),
            (b"www.uhu-banane.de", "www.uhu-banane.de"),
        )

        for pair in good_values:
            val = pair[0]
            expected = pair[1]

            LOG.debug(f"Testing AddressDescriptor with value {val!r}, expecting {expected!r} ...")
            test_obj.test_address = val
            LOG.debug(f"test_obj.test_address: {test_obj.test_address!r}")
            self.assertEqual(test_obj.test_address, expected)

        if self.verbose > 1:
            print()
        bad_values = (
            0,
            1.1,
            datetime.now(),
            "",
            "  ",
            ip_network("1.2.3.0/24"),
            ip_network("fe80::/64"),
        )

        for val in bad_values:
            LOG.debug(f"Testing AddressDescriptor with value {val!r} ...")
            with self.assertRaises((ValueError, TypeError)) as cm:
                test_obj.test_address = val
                LOG.debug(f"test_obj.test_address: {test_obj.test_address!r}")
            e = cm.exception
            LOG.debug("{cls} raised: {e}".format(cls=e.__class__.__name__, e=e))

    # -------------------------------------------------------------------------
    def test_ip_address_descriptors(self):
        """Test object with an IpAddressDescriptor."""
        LOG.info(self.get_method_doc())

        from fb_tools.descriptors import IpAddressDescriptor
        from datetime import datetime

        LOG.debug("Testing an IpAddressDescriptor.")

        class TestClass01:

            test_address = IpAddressDescriptor(
                name="test_address", maybe_none=True, default_value=None
            )

            def __init__(myself):
                """Init IpAddressDescriptor."""
                pass

        test_obj = TestClass01()

        LOG.debug(f"test_obj.test_address default: {test_obj.test_address!r}")
        self.assertIsNone(test_obj.test_address)

        good_values = (
            ("127.0.0.1", ip_address("127.0.0.1")),
            ("1.2.3.4", ip_address("1.2.3.4")),
            (ip_address("5.6.7.8"), ip_address("5.6.7.8")),
            ("fddc:d30b:7e5:0:4a2e:c:c565:a92b", ip_address("fddc:d30b:7e5:0:4a2e:c:c565:a92b")),
        )

        for pair in good_values:
            val = pair[0]
            expected = pair[1]

            LOG.debug(f"Testing AddressDescriptor with value {val!r}, expecting {expected!r} ...")
            test_obj.test_address = val
            LOG.debug(f"test_obj.test_address: {test_obj.test_address!r}")
            self.assertEqual(test_obj.test_address, expected)

        if self.verbose > 1:
            print()
        bad_values = (
            0,
            1.1,
            datetime.now(),
            "",
            "  ",
            "localhost",
            "www.uhu-banane.de",
            b"www.uhu-banane.de",
            "1.2.3.0/24",
            ip_network("1.2.3.0/24"),
            "fe80::/64",
            ip_network("fe80::/64"),
        )

        for val in bad_values:
            LOG.debug(f"Testing IpAddressDescriptor with value {val!r} ...")
            with self.assertRaises((ValueError, TypeError)) as cm:
                test_obj.test_address = val
                LOG.debug(f"test_obj.test_address: {test_obj.test_address!r}")
            e = cm.exception
            LOG.debug("{cls} raised: {e}".format(cls=e.__class__.__name__, e=e))

    # -------------------------------------------------------------------------
    def test_network_descriptors(self):
        """Test object with a IpNetworkDescriptor."""
        LOG.info(self.get_method_doc())

        from fb_tools.descriptors import IpNetworkDescriptor
        from datetime import datetime

        LOG.debug("Testing an IpNetworkDescriptor.")

        class TestClass01:

            test_network = IpNetworkDescriptor(
                name="test_network", maybe_none=True, default_value=None
            )

            def __init__(myself):
                """Init IpNetworkDescriptor."""
                pass

        test_obj = TestClass01()

        LOG.debug(f"test_obj.test_network default: {test_obj.test_network!r}")
        self.assertIsNone(test_obj.test_network)

        good_values = (
            ("127.0.0.1", ip_network("127.0.0.1/32")),
            ("1.2.3.0/24", ip_network("1.2.3.0/24")),
            (ip_network("1.2.3.0/24"), ip_network("1.2.3.0/24")),
            ("fe80::/64", ip_network("fe80::/64")),
        )

        for pair in good_values:
            val = pair[0]
            expected = pair[1]

            LOG.debug(
                f"Testing IpNetworkDescriptor with value {val!r}, expecting {expected!r} ..."
            )
            test_obj.test_network = val
            LOG.debug(f"test_obj.test_network: {test_obj.test_network!r}")
            self.assertEqual(test_obj.test_network, expected)

        bad_values = (
            0,
            1.1,
            datetime.now(),
            "",
            "  ",
            ip_address("1.2.3.4"),
            ip_address("fe80::"),
        )

        for val in bad_values:
            LOG.debug(f"Testing IpNetworkDescriptor with value {val!r} ...")
            with self.assertRaises((ValueError, TypeError)) as cm:
                test_obj.test_network = val
                LOG.debug(f"test_obj.test_network: {test_obj.test_network!r}")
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

    suite.addTest(TestDescriptors("test_import", verbose))
    suite.addTest(TestDescriptors("test_boolean_descriptor", verbose))
    suite.addTest(TestDescriptors("test_integer_descriptor", verbose))
    suite.addTest(TestDescriptors("test_float_descriptor", verbose))
    suite.addTest(TestDescriptors("test_path_descriptor", verbose))
    suite.addTest(TestDescriptors("test_string_descriptor", verbose))
    suite.addTest(TestDescriptors("test_string_array_descriptor", verbose))
    suite.addTest(TestDescriptors("test_version_descriptor", verbose))
    suite.addTest(TestDescriptors("test_encoding_descriptors", verbose))
    suite.addTest(TestDescriptors("test_datetime_descriptors", verbose))
    suite.addTest(TestDescriptors("test_address_descriptors", verbose))
    suite.addTest(TestDescriptors("test_ip_address_descriptors", verbose))
    suite.addTest(TestDescriptors("test_network_descriptors", verbose))

    runner = unittest.TextTestRunner(verbosity=verbose)

    result = runner.run(suite)


# =============================================================================

# vim: tabstop=4 expandtab shiftwidth=4 softtabstop=4 list
