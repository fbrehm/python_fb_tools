#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@summary: A module for a collection of descriptors.

These descriptors may be used for data properties in classes.

Descriptors let objects customize attribute lookup, storage, and deletion.
(See https://docs.python.org/3/howto/descriptor.html#descriptorhowto)

@author: Frank Brehm
@contact: frank@brehm-online.com
@copyright: © 2019 - 2026 Frank Brehm, Berlin
"""

from __future__ import absolute_import

# Standard modules
import codecs
import copy
import datetime
import logging
import os
from abc import ABCMeta, abstractmethod
from ipaddress import _BaseAddress
from ipaddress import _BaseNetwork
from ipaddress import ip_address
from ipaddress import ip_network
from numbers import Number
from pathlib import Path
from pathlib import PurePath
from pathlib import PurePosixPath
from re import Pattern

# Third party modules
from six import add_metaclass

try:
    from semver import Version
except ImportError:
    from semver import VersionInfo as Version


# Own modules
from . import DEFAULT_CODING_ERROR_HANDLER
from . import DEFAULT_ENCODING
from . import FrozenStringArray
from . import StringArray
from . import VALID_DECODE_ERROR_HANDLERS
from .common import is_sequence
from .common import to_bool
from .xlate import XLATOR

__version__ = "1.0.2"
LOG = logging.getLogger(__name__)

DEFAULT_DATETIME = datetime.datetime.fromtimestamp(0, datetime.timezone.utc)

_ = XLATOR.gettext


# =============================================================================
@add_metaclass(ABCMeta)
class BaseDescriptor:
    """
    Base descriptor as the parent of all following descriptors in this module.

    It provides the following properties:

    * name          - the name of the attribute of a class, which will will be
                      provided by the descriptor.
                      This is a mandatory option for __imit__.
                      Unfortunately I found no way to detect the name of the
                      provided class attribute.
    * _name         - identical with 'name', but with an additional leading underscrore.
                      Will be set automatically wth setting 'name'.
                      This property will be used for the underlaying attribute storing
                      the value.
    * maybe_none    - may the provided attributed be a None value.
    * readonly      - Is the provided property write protected or not.
                      To set the value of the attribute either set a proper
                      default value (if possible), or set the attribute
                      '_name' of the parent object.
    * default_value - The value of the provided attribute, als long as the value
                      of the attribute was not set before.
                      This is a mandatory option for __imit__.

    """

    # -------------------------------------------------------------------------
    def __init__(self, name, default_value, maybe_none=False, readonly=False):
        """Initialize the descriptor."""
        self.public_name = name
        self.private_name = "_" + name

        self.readonly = to_bool(readonly)
        self.maybe_none = to_bool(maybe_none)

        self.default_value = self.check_value(default_value, for_default=True)

    # -------------------------------------------------------------------------
    def __set_name__(self, owner, name):
        """Keep the name of the descriptor."""
        self.public_name = name
        self.private_name = "_" + name

    # -------------------------------------------------------------------------
    @abstractmethod
    def check_value(self, value, for_default=False):
        """
        Check the given value according to the destination of the current descriptor.

        This is an abstract method and hhas to be overridden by all derived classes.
        But it may be called as a super method.
        """
        if value is None and not self.maybe_none:
            if for_default:
                msg = _("The default value of attribute {a!r} must not be None.").format(
                    a=self.public_name
                )
            else:
                msg = _("The attribute {a!r} must not be None.").format(a=self.public_name)
            raise TypeError(msg)

        return value

    # -------------------------------------------------------------------------
    def __get__(self, instance, owner):
        """Get the data from instance object by the private name."""
        return getattr(instance, self.private_name, self.default_value)

    # -------------------------------------------------------------------------
    def __set__(self, instance, value):
        """Set the data in the instance object by the private name as a string value."""
        if self.readonly:
            msg = _("The attribute {!r} is set to readonly.").format(self.public_name)
            raise AttributeError(msg)

        if value is None:
            if self.maybe_none:
                setattr(instance, self.private_name, None)
                return
            msg = _("The attribute {a!r} must not be None.").format(a=self.public_name)
            raise TypeError(msg)

        val = self.check_value(value)
        setattr(instance, self.private_name, val)

    # -------------------------------------------------------------------------
    def __delete__(self, instance):
        """Call to delete the attribute on an instance instance of the owner class."""
        if hasattr(instance, self.private_name):
            delattr(instance, self.private_name)


# =============================================================================
class IntegerDescriptor(BaseDescriptor):
    """
    Descriptor for an integer attribute.

    It provides the following attributes additional to them of the BaseDescriptor:

    * lower_limit - if set (to an integer value), then the value of the descriptor
                    must be equal to or greater than this limit.
    * upper_limit - if set (to an integer value), then the value of the descriptor
                    must be equal to or less than this limit.
    * blocksize   - if set to a positive integer value greater than zero, than the
                    value of the descriptor must be a multiple of this blocksize.
    * choices     - if set to an iterable (list or tuple or similar object) containing
                    only integer values, than the value of the descriptor must be one
                    of the itms of the iterable.
    """

    # -------------------------------------------------------------------------
    def __init__(
        self,
        default_value=0,
        lower_limit=None,
        upper_limit=None,
        blocksize=None,
        choices=None,
        **kwargs,
    ):
        """Initialize the IntegerDescriptor descriptor."""
        kwargs["default_value"] = default_value

        self.lower_limit_msg = "Invalid value {v}, must be greater or equal than the lower limit."
        self.upper_limit_msg = "Invalid value {v}, must be less or equal than the upper limit."

        self.blocksize = None
        if blocksize is not None:
            bs = int(blocksize)
            if bs <= 0:
                msg = _("A block size must be a positive integer greater than zero.")
                raise ValueError(msg)
            self.blocksize = bs

        if lower_limit is None:
            self.lower_limit = None
        else:
            self.lower_limit = int(lower_limit)

        if upper_limit is None:
            self.upper_limit = None
        else:
            self.upper_limit = int(upper_limit)

        if (
            self.lower_limit is not None
            and self.upper_limit is not None
            and self.upper_limit < self.lower_limit
        ):
            msg = _(
                "The upper limit of an {} must be greater or equal to its lower_limit."
            ).format(self.__class__.__name__)
            raise ValueError(msg)

        self._check_choices(choices)
        self.choices = choices

        # LOG.debug("kwargs: " + pp(kwargs))
        super(IntegerDescriptor, self).__init__(**kwargs)

        self.lower_limit_msg = _(
            "Invalid value {{v}} of attribute {a}, must be greater or equal to {m}."
        ).format(a=self.public_name, m=self.lower_limit)

        self.upper_limit_msg = _(
            "Invalid value {{v}} of attribute {a}, must be less or equal to {m}."
        ).format(a=self.public_name, m=self.upper_limit)

    # -------------------------------------------------------------------------
    def _check_choices(self, choices):
        """Check the choices attribute for validity."""
        if choices is None:
            return

        if not is_sequence(choices):
            msg = _("Invalid {c} given (not a sequence): {v!r}.").format(c="choices", v=choices)
            raise TypeError(msg)

        if not choices:
            msg = _("Invalid {} given - empty sequence.").format("choices")
            raise ValueError(msg)

        for item in choices:
            if not isinstance(item, int):
                msg = _("Invalid {c} given - item {i!r} is not a {o} object.").format(
                    c="choices", i=item, o="int"
                )
                raise TypeError(msg)

    # -------------------------------------------------------------------------
    def check_value(self, value, for_default=False):
        """Check the given value."""
        val = super(IntegerDescriptor, self).check_value(value, for_default=for_default)
        if val is None:
            return None

        int_val = int(val)

        if (
            hasattr(self, "lower_limit")
            and self.lower_limit is not None
            and int_val < self.lower_limit
        ):
            msg = self.lower_limit_msg.format(v=int_val)
            raise ValueError(msg)

        if (
            hasattr(self, "upper_limit")
            and self.upper_limit is not None
            and int_val > self.upper_limit
        ):
            msg = self.upper_limit_msg.format(v=int_val)
            raise ValueError(msg)

        if self.blocksize is not None:
            mod = int_val % self.blocksize
            if mod:
                if hasattr(self, "public_name"):
                    msg = _("The attribute {a!r} must be a multiple of {bs}.").format(
                        a=self.public_name, bs=self.blocksize
                    )
                else:
                    msg = _("The attribute must be a multiple of {bs}.").format(bs=self.blocksize)
                msg += " " + _("Given: {!r}").format(int_val)
                raise ValueError(msg)

        if self.choices and int_val not in self.choices:
            if for_default:
                msg = _("The default value {!r} must be included in choices.").format(int_val)
            else:
                msg = _("The given value {!r} must be included in choices.").format(int_val)
            raise ValueError(msg)

        return int_val


# =============================================================================
class FloatDescriptor(BaseDescriptor):
    """
    Descriptor for an float attribute.

    It provides the following attributes additional to them of the BaseDescriptor:

    * lower_limit         - if set (to a float value), then the value of the descriptor
                            must be greater than this level, or, if include_lower_limit was
                            set to True, it may be equal to this level.
    * include_lower_limit - flag, whether the value of the descriptor may be equal to the
                            lower_limit or not (if this one was set).
    * upper_limit         - if set (to a float value), then the value of the descriptor
                            must be less than this level, or, if include_upper_limit was set
                            to True, it may be equal to this level.
    * include_upper_limit - flag, whether the value of the descriptor may be equal to the
                            upper_limit or not (if this one was set).
    """

    # -------------------------------------------------------------------------
    def __init__(
        self,
        default_value=0.0,
        lower_limit=None,
        include_lower_limit=True,
        upper_limit=None,
        include_upper_limit=True,
        **kwargs,
    ):
        """Initialize the FloatDescriptor."""
        kwargs["default_value"] = default_value

        if lower_limit is None:
            self.lower_limit = None
        else:
            self.lower_limit = float(lower_limit)

        self.include_lower_limit = to_bool(include_lower_limit)

        if upper_limit is None:
            self.upper_limit = None
        else:
            self.upper_limit = float(upper_limit)

        self.include_upper_limit = to_bool(include_upper_limit)

        if self.include_lower_limit:
            self.lower_limit_msg = (
                "Invalid value {v}, must be greater or equal than the lower limit."
            )
        else:
            self.lower_limit_msg = "Invalid value {v}, must be greater than the lower limit."

        if self.include_upper_limit:
            self.upper_limit_msg = "Invalid value {v}, must be less or equal than the upper limit."
        else:
            self.upper_limit_msg = "Invalid value {v}, must be less than the upper limit."

        if (
            self.lower_limit is not None
            and self.upper_limit is not None
            and self.upper_limit < self.lower_limit
        ):
            msg = _(
                "The upper limit of an {} must be greater or equal to its lower_limit."
            ).format(self.__class__.__name__)
            raise ValueError(msg)

        # LOG.debug("kwargs: " + pp(kwargs))
        super(FloatDescriptor, self).__init__(**kwargs)

        if self.include_lower_limit:
            self.lower_limit_msg = _(
                "Invalid value {{v}} of attribute {a}, must be greater or equal to {m}."
            )
        else:
            self.lower_limit_msg = _(
                "Invalid value {{v}} of attribute {a}, must be greater to {m}."
            )

        self.lower_limit_msg = self.lower_limit_msg.format(a=self.public_name, m=self.lower_limit)

        if self.include_upper_limit:
            self.upper_limit_msg = _(
                "Invalid value {{v}} of attribute {a}, must be less or equal to {m}."
            )
        else:
            self.upper_limit_msg = _("Invalid value {{v}} of attribute {a}, must be less to {m}.")

        self.upper_limit_msg = self.upper_limit_msg.format(a=self.public_name, m=self.upper_limit)

    # -------------------------------------------------------------------------
    def check_value(self, value, for_default=False):
        """Check the given value."""
        val = super(FloatDescriptor, self).check_value(value, for_default=for_default)
        if val is None:
            return None

        float_val = float(val)

        if hasattr(self, "lower_limit") and self.lower_limit is not None:
            if self.include_lower_limit and float_val < self.lower_limit:
                msg = self.lower_limit_msg.format(v=float_val)
                raise ValueError(msg)
            if not self.include_lower_limit and float_val <= self.lower_limit:
                msg = self.lower_limit_msg.format(v=float_val)
                raise ValueError(msg)

        if hasattr(self, "upper_limit") and self.upper_limit is not None:
            if self.include_upper_limit and float_val > self.upper_limit:
                msg = self.upper_limit_msg.format(v=float_val)
                raise ValueError(msg)
            if not self.include_upper_limit and float_val >= self.upper_limit:
                msg = self.upper_limit_msg.format(v=float_val)
                raise ValueError(msg)

        return float_val


# =============================================================================
class BooleanDescriptor(BaseDescriptor):
    """
    Descriptor for a boolean attribute.

    This descriptor has no additional attributes to them of the BaseDescriptor.

    The value of this attribute may be set to a boolean valuue or to a arbirary value,
    which can easily be interpreted as a boolean value, like the numbers 0 and 1, or the strings
    "true", "false", "yes", "no" and so on. In the latter case it will be converted
    to a boolean value.
    """

    # -------------------------------------------------------------------------
    def __init__(self, default_value=False, **kwargs):
        """Initialize the BooleanDescriptor descriptor."""
        kwargs["default_value"] = default_value
        super(BooleanDescriptor, self).__init__(**kwargs)

    # -------------------------------------------------------------------------
    def check_value(self, value, for_default=False):
        """Check the given value."""
        val = super(BooleanDescriptor, self).check_value(value, for_default=for_default)
        if val is None:
            return None

        return to_bool(val)


# =============================================================================
class PathDescriptor(BaseDescriptor):
    r"""
    Descriptor for a field containing a common file path.

    It provides the following attributes additional to them of the BaseDescriptor:

    * must_absolute - flag, that the value of the descriptor must be an absolute path.
                      It is mutually exclusive to 'not_absolute',
    * not_absolute  - flag, that the value of the descriptor must not be an absolute path.
                      It is mutually exclusive to 'must_absolute'.
    * posix         - flag, that the given Path like object as the value of the descriptor
                      must be a PosixPath or PurePosixPath object, and not a WindowsPath.
                      Caution: this check does not work, if the value is given as a string
                      object, and not a Path like object. So the value 'C:\User\uhu.txt'
                      given in a Linux environment will be accepted as a valid value.
    * pure_path     - flag to handle the value as a PurePath and not as a concrete path.
                      That means, that all methods like stat(), exists() a.s.o. cannot be
                      executed with this path.
    * must_exists   - the given value must be an existing path in the filesystem.
    * filetype      - if given as one of "file", "dir", "symlink", "socket", "fifo",
                      "block_device" or "character_device", and the value is an existing
                      path in the file system, than the file type of this path will be checked
                      against this attribute.
    * readable      - if set and the value is an existing path in the file system, this path
                      must be readable for the effective user.
    * writeable     - if set and the value is an existing path in the file system, this path
                      must be writeable for the effective user.
    """

    valid_types = {
        "f": "file",
        "file": "file",
        "d": "directory",
        "dir": "directory",
        "directory": "directory",
        "l": "symlink",
        "symlink": "symlink",
        "s": "socket",
        "socket": "socket",
        "fifo": "fifo",
        "b": "block_device",
        "block": "block_device",
        "block_device": "block_device",
        "c": "char_device",
        "char": "char_device",
        "char_device": "char_device",
        "character_device": "char_device",
    }

    type_name = {
        "file": _("regular file"),
        "directory": _("directory"),
        "symlink": _("symbolic link"),
        "socket": _("Unix socket"),
        "fifo": _("FIFO"),
        "block_device": _("block device"),
        "char_device": _("character_device"),
    }

    # -------------------------------------------------------------------------
    def __init__(
        self,
        default_value="",
        must_absolute=False,
        not_absolute=False,
        posix=False,
        pure_path=False,
        must_exists=False,
        filetype=None,
        readable=False,
        writeable=False,
        **kwargs,
    ):
        """Initialize the PathDescriptor descriptor."""
        kwargs["default_value"] = default_value

        self.must_absolute = to_bool(must_absolute)
        self.not_absolute = to_bool(not_absolute)
        self.posix = to_bool(posix)
        self.pure_path = to_bool(pure_path)
        self.must_exists = to_bool(must_exists)
        self.readable = to_bool(readable)
        self.writeable = to_bool(writeable)
        self.filetype = None

        if filetype is not None:
            ftype = str(filetype).strip().lower()
            if ftype != "":
                if ftype not in self.valid_types:
                    msg = _("Invalid file type {!r} given.").format(filetype)
                    raise TypeError(msg)
                self.filetype = self.valid_types[ftype]

        super(PathDescriptor, self).__init__(**kwargs)

        if self.must_absolute and self.not_absolute:
            msg = _(
                "Properties {ma!r} and {na!r} of attribute {a!r} must not be {t} at the same time."
            ).format(ma="must_absolute", na="not_absolute", a=self.public_name, t="True")
            raise AttributeError(msg)

    # -------------------------------------------------------------------------
    def check_value(self, value, for_default=False):
        """Check the given value."""
        val = super(PathDescriptor, self).check_value(value, for_default=for_default)
        if val is None:
            return None

        if isinstance(val, PurePath):
            if self.posix and not isinstance(val, PurePosixPath):
                if for_default:
                    msg = _(
                        "The default value of {a!r} {p!r} is a WindowsPath, "
                        "but a PosixPath is required."
                    ).format(a=self.public_name, p=str(val))
                else:
                    msg = _(
                        "The given path of {a!r} {p!r} is a WindowsPath, "
                        "but a PosixPath is required."
                    ).format(a=self.public_name, p=str(val))
                raise ValueError(msg)
            path = value
        else:
            if self.pure_path:
                path = PurePath(value)
            else:
                path = Path(value)

        if self.must_exists:
            if not isinstance(path, Path):
                msg = _("Object {!r} is not a concrete path.").format(str(path))
                raise TypeError(msg)
            if not path.exists():
                msg = _("Path {!r} does not exists.").format(str(path))
                raise ValueError(msg)

        if isinstance(path, Path):
            if self.filetype is not None and path.exists():
                self._check_filetype(path)

            eids = False
            if os.supports_effective_ids:
                eids = True

            if path.exists() and self.readable:
                if not os.access(path, os.R_OK, effective_ids=eids):
                    msg = _("File {!r} is not readable.").format(str(path))
                    raise PermissionError(msg)

            if path.exists() and self.writeable:
                if not os.access(path, os.W_OK, effective_ids=eids):
                    msg = _("File {!r} is not writeable.").format(str(path))
                    raise PermissionError(msg)

        self._check_absoluteness(path, for_default)

        return path

    # -------------------------------------------------------------------------
    def _check_absoluteness(self, path, for_default=False):

        if self.must_absolute:
            if not path.is_absolute():
                if for_default:
                    msg = _(
                        "The default value of {a!r} must be an absolute path, given {p!r}."
                    ).format(a=self.public_name, p=str(path))
                else:
                    msg = _("The attribute {a!r} must be an absolute path, given {p!r}.").format(
                        a=self.public_name, p=str(path)
                    )
                raise ValueError(msg)
        elif self.not_absolute:
            if path.is_absolute():
                if for_default:
                    msg = _(
                        "The default value of {a!r} must not be an absolute path, given {p!r}."
                    ).format(a=self.public_name, p=str(path))
                else:
                    msg = _(
                        "The attribute {a!r} must not be an absolute path, given {p!r}."
                    ).format(a=self.public_name, p=str(path))
                raise ValueError(msg)

    # -------------------------------------------------------------------------
    def _check_filetype(self, path):

        if self.filetype == "file" and not path.is_file():
            msg = _("Path {p!r} is not a {t}.").format(p=str(path), t=self.type_name["file"])
            raise ValueError(msg)
        if self.filetype == "directory" and not path.is_dir():
            msg = _("Path {p!r} is not a {t}.").format(p=str(path), t=self.type_name["directory"])
            raise ValueError(msg)
        if self.filetype == "symlink" and not path.is_symlink():
            msg = _("Path {p!r} is not a {t}.").format(p=str(path), t=self.type_name["symlink"])
            raise ValueError(msg)
        if self.filetype == "socket" and not path.is_socket():
            msg = _("Path {p!r} is not a {t}.").format(p=str(path), t=self.type_name["socket"])
            raise ValueError(msg)
        if self.filetype == "fifo" and not path.is_fifo():
            msg = _("Path {p!r} is not a {t}.").format(p=str(path), t=self.type_name["fifo"])
            raise ValueError(msg)
        if self.filetype == "block_device" and not path.is_block_device():
            msg = _("Path {p!r} is not a {t}.").format(
                p=str(path), t=self.type_name["block_device"]
            )
            raise ValueError(msg)
        if self.filetype == "char_device" and not path.is_char_device():
            msg = _("Path {p!r} is not a {t}.").format(
                p=str(path), t=self.type_name["char_device"]
            )
            raise ValueError(msg)


# =============================================================================
class StringDescriptor(BaseDescriptor):
    """
    Descriptor for a string attribute.

    The value of this decriptor is always a native Python str object (except the None
    value is allowed).

    So if a bytes or bytearray object is assigned, it will be decoded to a str object with
    the encoding and error handler of the init of this descriptor.

    It provides the following attributes additional to them of the BaseDescriptor:

    * lowcase          - Convert all characters of the value into lowcase on assigning.
                         It is mutually exclusive to 'upcase'.
    * upcase           - Convert all characters of the value into upcase on assigning.
                         It is mutually exclusive to 'downcase'.
    * stripped         - Strip the value (on both ends) on assigning.
    * not_empty        - The assigned value must not be an empty string. A None value is
                         a different thing and will be controlled by the 'maybe_none' attribute.
                         If 'stripped' is False, and a string of at least one whitespace is
                         assigned, then the value will be considered as not empty.
    * raise_on_non_str - handles assignments of a value, which is neither a None, str, bytes
                         nor a bytearray object. If it is True, a TypeError is raised, otherwise
                         the value will by typecasted into a str object.
    * choices          - if set to an iterable (list or tuple or similar object) containing
                         only str values, than the value of the descriptor must be one
                         of the itms of the iterable.
    * encoding         - The encoding used for decoding, if a byte or bytearray will be assigned.
    * error_handler    - The error handler used for decoding, if a byte or bytearray will
                         be assigned. For valid arror handlers see:
                         https://docs.python.org/3/library/codecs.html#error-handlers
    * re_pattern       - If set, it must be a compiled regular expression, which will be used
                         for checking the value on assigning it.
    """

    default_encoding = DEFAULT_ENCODING
    default_coding_error_handler = DEFAULT_CODING_ERROR_HANDLER

    # -------------------------------------------------------------------------
    def __init__(
        self,
        default_value="",
        lowcase=False,
        upcase=False,
        stripped=False,
        not_empty=False,
        raise_on_non_str=False,
        choices=None,
        encoding=None,
        error_handler=None,
        re_pattern=None,
        **kwargs,
    ):
        """Initialize the StringDescriptor descriptor."""
        kwargs["default_value"] = default_value

        self.lowcase = to_bool(lowcase)
        self.upcase = to_bool(upcase)
        self.stripped = to_bool(stripped)
        self.not_empty = to_bool(not_empty)
        self.raise_on_non_str = to_bool(raise_on_non_str)

        if encoding is None:
            encoding = self.default_encoding
        codec_info = codecs.lookup(str(encoding))
        self.encoding = codec_info.name

        given_error_handler = error_handler
        if error_handler is None:
            given_error_handler = self.default_coding_error_handler
        given_error_handler = str(given_error_handler).strip().lower()
        if given_error_handler in VALID_DECODE_ERROR_HANDLERS:
            self.error_handler = given_error_handler
        else:
            msg = _(
                "Invalid coding error handler {hdlr!r} given on init of a {cls} object."
            ).format(hdlr=error_handler, cls=self.__class__.__name__)
            raise LookupError(msg)

        self._check_choices(choices)
        self.choices = choices

        self.re_pattern = None
        if re_pattern is not None:
            if re_pattern.__class__ is not Pattern:
                msg = (
                    "Invalid regex pattern {r!r} given on init of a {cls} object, "
                    "must be a compiled re pattern."
                ).format(r=re_pattern, cls=self.__class__.__name__)
                raise TypeError(msg)
            self.re_pattern = re_pattern

        super(StringDescriptor, self).__init__(**kwargs)

        if self.lowcase and self.upcase:
            msg = _(
                "The properties {lc!r} and {uc!r} of attribute {a!r} must not be set to {w} "
                "at the same time."
            ).format(lc="lowcase", uc="upcase", a=self.public_name, w="True")
            raise ValueError(msg)

    # -------------------------------------------------------------------------
    def _check_choices(self, choices):
        """Check the choices attribute for validity."""
        if choices is None:
            return

        if not is_sequence(choices):
            msg = _("Invalid {c} given (not a sequence): {v!r}.").format(c="choices", v=choices)
            raise TypeError(msg)

        if not choices:
            msg = _("Invalid {} given - empty sequence.").format("choices")
            raise ValueError(msg)

        for item in choices:
            if not isinstance(item, str):
                msg = _("Invalid {c} given - item {i!r} is not a {o} object.").format(
                    c="choices", i=item, o="str"
                )
                raise TypeError(msg)

        if self.lowcase:
            for item in choices:
                if item != item.lower():
                    msg = _("Invalid {c} given - item {i!r} has non lowcase characters.").format(
                        c="choices", i=item
                    )
                    raise ValueError(msg)
        elif self.upcase:
            for item in choices:
                if item != item.upper():
                    msg = _("Invalid {c} given - item {i!r} has non upcase characters.").format(
                        c="choices", i=item
                    )
                    raise ValueError(msg)

    # -------------------------------------------------------------------------
    def check_value(self, value, for_default=False):
        """Check the given value."""
        val = super(StringDescriptor, self).check_value(value, for_default=for_default)
        if val is None:
            return None

        if isinstance(value, str):
            val = value
        elif isinstance(value, (bytes, bytearray)):
            val = value.decode(encoding=self.encoding, errors=self.error_handler)
        elif self.raise_on_non_str:
            if for_default:
                msg = _(
                    "Invalid type {typ} of {v!r} as default value for attribute {a!r}."
                ).format(typ=value.__class__.__name__, v=value, a=self.public_name)
            else:
                msg = _("Invalid type {typ} of {v!r} given for attribute {a!r}.").format(
                    typ=value.__class__.__name__, v=value, a=self.public_name
                )
            raise TypeError(msg)
        else:
            val = str(value)

        if self.lowcase:
            val = val.lower()
        elif self.upcase:
            val = val.upper()
        if self.stripped:
            val = val.strip()
        if self.not_empty and val == "":
            if for_default:
                msg = _("The default value of ttribute {a!r} must not be empty.").format(
                    a=self.public_name
                )
            else:
                msg = _("The attribute {a!r} must not be empty.").format(a=self.public_name)
            raise ValueError(msg)

        if self.choices and val not in self.choices:
            if for_default:
                msg = _("The default value {!r} must be included in choices.").format(val)
            else:
                msg = _("The given value {!r} must be included in choices.").format(val)
            raise ValueError(msg)

        if self.re_pattern is not None:
            if not self.re_pattern.search(val):
                msg = _("Value {val!r} for attribute {a!r} does not match pattern {p!r}.").format(
                    val=val, a=self.public_name, p=self.re_pattern.pattern
                )
                raise ValueError(msg)

        return val


# =============================================================================
class StringArrayDescriptor(BaseDescriptor):
    """
    Descriptor for an attribute of an array of strings.

    Internally a fb_tools.colcts.FrozenStringArray or fb_tools.colcts.StringArray will be
    used to store the value of this descriptor (which one depends on the attribute
    'readonly' of this descriptor).

    The value, which should be assigned, must be an iterable, where its items are
    handled like a StringDescriptor decorator.

    It provides the following attributes additional to them of the BaseDescriptor:

    * lowcase          - Convert all characters of the values of the  into lowcase on assigning.
                         It is mutually exclusive to 'upcase'.
    * upcase           - Convert all characters of the value into upcase on assigning.
                         It is mutually exclusive to 'downcase'.
    * stripped         - Strip the value (on both ends) on assigning.
    * not_empty        - The assigned value must not be an empty string. A None value is
                         a different thing and will be controlled by the 'maybe_none' attribute.
                         If 'stripped' is False, and a string of at least one whitespace is
                         assigned, then the value will be considered as not empty.
    * raise_on_non_str - handles assignments of a value, which is neither a None, str, byte
                         nor a bytearray. If it is True, a TypeError is raised, otherwise
                         the value will by typecasted into a str object.
    * choices          - if set to an iterable (list or tuple or similar object) containing
                         only str values, than the value of the descriptor must be one
                         of the itms of the iterable.
    * encoding         - The encoding used for decoding, if a byte or bytearray will be assigned.
    * error_handler    - The error handler used for decoding, if a byte or bytearray will
                         be assigned. For valid arror handlers see:
                         https://docs.python.org/3/library/codecs.html#error-handlers
    """

    class_params = StringArray.class_param_names

    # -------------------------------------------------------------------------
    def __init__(
        self,
        name,
        default_value=None,
        maybe_none=False,
        readonly=False,
        **kwargs,
    ):
        """Initialize the StringDescriptor descriptor."""
        if default_value is None:
            default_value = []
        self._array_params = {}
        parent_params = {
            "name": name,
            "default_value": default_value,
            "maybe_none": maybe_none,
            "readonly": readonly,
        }
        for param in kwargs.keys():
            value = kwargs[param]
            if param in self.class_params:
                self._array_params[param] = value
            else:
                msg = _("Unknown parameter {p!r} givin on init af a {c}.").format(
                    p=param, c=self.__class__.__name__
                )
                raise AttributeError(msg)

        super(StringArrayDescriptor, self).__init__(**parent_params)

    # -------------------------------------------------------------------------
    def check_value(self, value, for_default=False):
        """Check the given value."""
        val = super(StringArrayDescriptor, self).check_value(value, for_default=for_default)
        if val is None:
            return None

        if self.readonly:
            array = FrozenStringArray(value, **self._array_params)
        else:
            array = StringArray(value, **self._array_params)

        return array


# =============================================================================
class VersionDescriptor(BaseDescriptor):
    """
    Descriptor for a version attribute.

    It provides a semver.Version object as the value.
    On assigning a str object, this will be typecasted into a semver.Version object.

    This descriptor has no additional attributes to them of the BaseDescriptor.
    """

    # -------------------------------------------------------------------------
    def __init__(self, default_value="0.0.0", **kwargs):
        """Initialize the VersionDescriptor."""
        kwargs["default_value"] = default_value
        super(VersionDescriptor, self).__init__(**kwargs)

    # -------------------------------------------------------------------------
    def check_value(self, value, for_default=False):
        """Check the given value."""
        val = super(VersionDescriptor, self).check_value(value, for_default=for_default)
        if val is None:
            return None

        if isinstance(val, Version):
            return val

        return Version.parse(val)


# =============================================================================
class EncodingDescriptor(BaseDescriptor):
    """
    Descriptor for a encoding attribute.

    This descriptor keeps as value a str object, which can be used for decoding
    bytes or bytearray objects into str objects.

    On assigning a value to the descriptor the correct caconical name of this encoding
    by a lookup in the codecs package. So if e.g. 'latin1' should be assigned, the
    the encoding gets as value 'iso8859-1', which is the canonical name of 'latin1'.
    """

    # -------------------------------------------------------------------------
    def __init__(self, default_value=DEFAULT_ENCODING, **kwargs):
        """Initialize the EncodingDescriptor."""
        kwargs["default_value"] = default_value
        super(EncodingDescriptor, self).__init__(**kwargs)

    # -------------------------------------------------------------------------
    def check_value(self, value, for_default=False):
        """Check the given value."""
        val = super(EncodingDescriptor, self).check_value(value, for_default=for_default)
        if val is None:
            return None

        if not isinstance(val, str):
            msg = _(
                "Value {v!r} of attribute {a!r} must be a {s!r} object, "
                "but is a {c!r} object instead."
            ).format(v=val, s="str", a=self.public_name, c=value.__class__.__name__)
            raise TypeError(msg)

        encoder = codecs.lookup(val)
        return encoder.name


# =============================================================================
class DatetimeDescriptor(BaseDescriptor):
    """
    Descriptor for a datetime attribute.

    This descriptor keeps a datetime.datetime object as its value in the end.

    You may assign different kinds of values to this descriptor.
    On assigning a datetime.datetime object, this will be taken as the value.
    On assigning a datetime.date object a datetime.datetime object with this date and a time
    of 00:00 will be taken.
    On assigning a str, bytes or bytearray object it will be tries to interprete this
    as a ISO 8601 formatted date string. Until Python 3.10 only correct ISO 8601 formatted
    strings are accepted, since Python 3.11 some more formats are accepted.
    On assigning a numeric value (int or float), this will be interpreted as a
    UNIX timestamp in the time zone UTC.
    On assigning a list or tuple this will be used as a argument list for constructing a
    datetime.datetime object.
    Assigning a value of another class lead to a TypeError.

    It provides the following attributes additional to them of the BaseDescriptor:

    * encoding      - The encoding used for decoding, if a byte or bytearray will be assigned.
    * error_handler - The error handler used for decoding, if a byte or bytearray will
                      be assigned. For valid arror handlers see:
                      https://docs.python.org/3/library/codecs.html#error-handlers
    """

    default_encoding = DEFAULT_ENCODING
    default_coding_error_handler = DEFAULT_CODING_ERROR_HANDLER

    # -------------------------------------------------------------------------
    def __init__(
        self, encoding=None, error_handler=None, default_value=DEFAULT_DATETIME, **kwargs
    ):
        """Initialize the DatetimeDescriptor."""
        kwargs["default_value"] = default_value

        if encoding is None:
            encoding = self.default_encoding
        codec_info = codecs.lookup(str(encoding))
        self.encoding = codec_info.name

        given_error_handler = error_handler
        if error_handler is None:
            given_error_handler = self.default_coding_error_handler
        given_error_handler = str(given_error_handler).strip().lower()
        if given_error_handler in VALID_DECODE_ERROR_HANDLERS:
            self.error_handler = given_error_handler
        else:
            msg = _(
                "Invalid coding error handler {hdlr!r} given on init of a {cls} object."
            ).format(hdlr=error_handler, cls=self.__class__.__name__)
            raise LookupError(msg)

        super(DatetimeDescriptor, self).__init__(**kwargs)

    # -------------------------------------------------------------------------
    def check_value(self, value, for_default=False):
        """Check the given value."""
        val = super(DatetimeDescriptor, self).check_value(value, for_default=for_default)
        if val is None:
            return None

        if isinstance(val, datetime.datetime):
            return copy.copy(val)

        if isinstance(val, datetime.date):
            return datetime.datetime(val.year, val.month, val.day)

        if isinstance(val, Number):
            return datetime.datetime.fromtimestamp(val, datetime.timezone.utc)

        val_str = None
        if isinstance(value, str):
            val_str = val
        elif isinstance(value, (bytes, bytearray)):
            val_str = val.decode(encoding=self.encoding, errors=self.error_handler)
        elif is_sequence(val):
            return datetime.datetime(*val)
        else:
            attr = ""
            if hasattr(self, "public_name"):
                attr = " {!r}".format(self.public_name)
            if for_default:
                msg = _("Invalid default value {v!r} for attribute{a}.").format(v=val, a=attr)
            else:
                msg = _("Invalid value {v!r} for attribute{a}.").format(v=val, a=attr)
            raise TypeError(msg)

        return datetime.datetime.fromisoformat(val_str)


# =============================================================================
class AddressDescriptor(BaseDescriptor):
    """
    Descriptor for a hostname or IP address.

    The provided value is either an IPv4Address, an IPv6Address or a str (as a hostname).

    It provides the following attributes additional to them of the BaseDescriptor:

    * encoding      - The encoding used for decoding, if a byte or bytearray will be assigned.
    * error_handler - The error handler used for decoding, if a byte or bytearray will
                      be assigned. For valid arror handlers see:
                      https://docs.python.org/3/library/codecs.html#error-handlers
    """

    default_encoding = DEFAULT_ENCODING
    default_coding_error_handler = DEFAULT_CODING_ERROR_HANDLER

    # -------------------------------------------------------------------------
    def __init__(self, encoding=None, error_handler=None, default_value="localhost", **kwargs):
        """Initialize the AddressDescriptor descriptor."""
        kwargs["default_value"] = default_value

        if encoding is None:
            encoding = self.default_encoding
        codec_info = codecs.lookup(str(encoding))
        self.encoding = codec_info.name

        given_error_handler = error_handler
        if error_handler is None:
            given_error_handler = self.default_coding_error_handler
        given_error_handler = str(given_error_handler).strip().lower()
        if given_error_handler in VALID_DECODE_ERROR_HANDLERS:
            self.error_handler = given_error_handler
        else:
            msg = _(
                "Invalid coding error handler {hdlr!r} given on init of a {cls} object."
            ).format(hdlr=error_handler, cls=self.__class__.__name__)
            raise LookupError(msg)

        super(AddressDescriptor, self).__init__(**kwargs)

    # -------------------------------------------------------------------------
    def check_value(self, value, for_default=False):
        """Check the given value."""
        val = super(AddressDescriptor, self).check_value(value, for_default=for_default)
        if val is None:
            return None

        if isinstance(val, _BaseAddress):
            return val

        val_str = None
        if isinstance(value, str):
            val_str = val
        elif isinstance(value, (bytes, bytearray)):
            val_str = val.decode(encoding=self.encoding, errors=self.error_handler)
        else:
            if for_default:
                msg = _(
                    "Invalid type {typ} of {v!r} as default value for attribute {a!r}."
                ).format(typ=value.__class__.__name__, v=value, a=self.public_name)
            else:
                msg = _("Invalid type {typ} of {v!r} given for attribute {a!r}.").format(
                    typ=value.__class__.__name__, v=value, a=self.public_name
                )
            raise TypeError(msg)

        val_str = val_str.strip().lower()
        if val_str == "":
            if for_default:
                msg = _("The default value of attribute {a!r} must not be empty.").format(
                    a=self.public_name
                )
            else:
                msg = _("The attribute {a!r} must not be empty.").format(a=self.public_name)
            raise ValueError(msg)

        try:
            addr = ip_address(val_str)
        except ValueError:
            return val_str

        return addr


# =============================================================================
class IpAddressDescriptor(BaseDescriptor):
    """
    Descriptor for an IP address.

    The provided value is either an IPv4Address or an IPv6Address.

    It provides the following attributes additional to them of the BaseDescriptor:

    * encoding      - The encoding used for decoding, if a byte or bytearray will be assigned.
    * error_handler - The error handler used for decoding, if a byte or bytearray will
                      be assigned. For valid arror handlers see:
                      https://docs.python.org/3/library/codecs.html#error-handlers
    """

    default_encoding = DEFAULT_ENCODING
    default_coding_error_handler = DEFAULT_CODING_ERROR_HANDLER

    # -------------------------------------------------------------------------
    def __init__(self, encoding=None, error_handler=None, default_value="localhost", **kwargs):
        """Initialize the IpAddressDescriptor descriptor."""
        kwargs["default_value"] = default_value

        if encoding is None:
            encoding = self.default_encoding
        codec_info = codecs.lookup(str(encoding))
        self.encoding = codec_info.name

        given_error_handler = error_handler
        if error_handler is None:
            given_error_handler = self.default_coding_error_handler
        given_error_handler = str(given_error_handler).strip().lower()
        if given_error_handler in VALID_DECODE_ERROR_HANDLERS:
            self.error_handler = given_error_handler
        else:
            msg = _(
                "Invalid coding error handler {hdlr!r} given on init of a {cls} object."
            ).format(hdlr=error_handler, cls=self.__class__.__name__)
            raise LookupError(msg)

        super(IpAddressDescriptor, self).__init__(**kwargs)

    # -------------------------------------------------------------------------
    def check_value(self, value, for_default=False):
        """Check the given value."""
        val = super(IpAddressDescriptor, self).check_value(value, for_default=for_default)
        if val is None:
            return None

        if isinstance(val, _BaseAddress):
            return val

        val_str = None
        if isinstance(value, str):
            val_str = val
        elif isinstance(value, (bytes, bytearray)):
            val_str = val.decode(encoding=self.encoding, errors=self.error_handler)
        else:
            if for_default:
                msg = _(
                    "Invalid type {typ} of {v!r} as default value for attribute {a!r}."
                ).format(typ=value.__class__.__name__, v=value, a=self.public_name)
            else:
                msg = _("Invalid type {typ} of {v!r} given for attribute {a!r}.").format(
                    typ=value.__class__.__name__, v=value, a=self.public_name
                )
            raise TypeError(msg)

        val_str = val_str.strip().lower()
        if val_str == "":
            if for_default:
                msg = _("The default value of attribute {a!r} must not be empty.").format(
                    a=self.public_name
                )
            else:
                msg = _("The attribute {a!r} must not be empty.").format(a=self.public_name)
            raise ValueError(msg)

        addr = ip_address(val_str)
        return addr


# =============================================================================
class IpNetworkDescriptor(BaseDescriptor):
    """
    Descriptor for a hostname or IP address.

    The provided value is either an IPv4Network or an IPv6Network.

    It provides the following attributes additional to them of the BaseDescriptor:

    * encoding      - The encoding used for decoding, if a byte or bytearray will be assigned.
    * error_handler - The error handler used for decoding, if a byte or bytearray will
                      be assigned. For valid arror handlers see:
                      https://docs.python.org/3/library/codecs.html#error-handlers
    """

    default_encoding = DEFAULT_ENCODING
    default_coding_error_handler = DEFAULT_CODING_ERROR_HANDLER

    # -------------------------------------------------------------------------
    def __init__(self, encoding=None, error_handler=None, default_value="0.0.0.0/0", **kwargs):
        """Initialize the IpNetworkDescriptor descriptor."""
        kwargs["default_value"] = default_value

        if encoding is None:
            encoding = self.default_encoding
        codec_info = codecs.lookup(str(encoding))
        self.encoding = codec_info.name

        given_error_handler = error_handler
        if error_handler is None:
            given_error_handler = self.default_coding_error_handler
        given_error_handler = str(given_error_handler).strip().lower()
        if given_error_handler in VALID_DECODE_ERROR_HANDLERS:
            self.error_handler = given_error_handler
        else:
            msg = _(
                "Invalid coding error handler {hdlr!r} given on init of a {cls} object."
            ).format(hdlr=error_handler, cls=self.__class__.__name__)
            raise LookupError(msg)

        super(IpNetworkDescriptor, self).__init__(**kwargs)

    # -------------------------------------------------------------------------
    def check_value(self, value, for_default=False):
        """Check the given value."""
        val = super(IpNetworkDescriptor, self).check_value(value, for_default=for_default)
        if val is None:
            return None

        if isinstance(val, _BaseNetwork):
            return val

        val_str = None
        if isinstance(value, str):
            val_str = val
        elif isinstance(value, (bytes, bytearray)):
            val_str = val.decode(encoding=self.encoding, errors=self.error_handler)
        else:
            if for_default:
                msg = _(
                    "Invalid type {typ} of {v!r} as default value for attribute {a!r}."
                ).format(typ=value.__class__.__name__, v=value, a=self.public_name)
            else:
                msg = _("Invalid type {typ} of {v!r} given for attribute {a!r}.").format(
                    typ=value.__class__.__name__, v=value, a=self.public_name
                )
            raise TypeError(msg)

        val_str = val_str.strip()
        if val_str == "":
            if for_default:
                msg = _("The default value of attribute {a!r} must not be empty.").format(
                    a=self.public_name
                )
            else:
                msg = _("The attribute {a!r} must not be empty.").format(a=self.public_name)
            raise ValueError(msg)

        network = ip_network(val_str)
        return network


# =============================================================================
if __name__ == "__main__":

    pass

# =============================================================================

# vim: tabstop=4 expandtab shiftwidth=4 softtabstop=4 list
