#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@summary: A module for providing a configuration based on multiple configuration files.

@author: Frank Brehm
@contact: frank@brehm-online.com
@copyright: © 2018 - 2026 by Frank Brehm, Berlin
"""

from __future__ import absolute_import

# Standard module
import codecs
import copy
import logging
import os
import pathlib
import re
import stat
import sys
from pathlib import Path

# Third party modules
import six

HAS_YAML = False
try:
    import yaml  # noqa:F401
    HAS_YAML = True
except ImportError:
    pass

HAS_HJSON = False
try:
    import hjson  # noqa:F401
    HAS_HJSON = True
except ImportError:
    pass

HAS_TOML = False
try:
    import tomllib as toml  # noqa:F401
    HAS_TOML = True
except ImportError:
    try:
        import tomli as toml  # noqa:F401
        HAS_TOML = True
    except ImportError:
        pass


# Own modules
from . import DEFAULT_ENCODING
from .any_config import AnyConfigHandler
from .common import is_sequence, pp, to_bool, to_str
from .errors import MultiConfigError
from .handling_obj import HandlingObject
from .merge import merge_structure
from .obj import FbBaseObject
from .xlate import XLATOR, format_list

__version__ = "3.0.0"

LOG = logging.getLogger(__name__)

_ = XLATOR.gettext


# =============================================================================
class BaseMultiConfig(FbBaseObject):
    """
    A base class for providing a configuration based in different config files.

    It provides methods to read it from configuration files.
    """

    default_encoding = DEFAULT_ENCODING

    default_stems = []
    default_config_dir = "fb-tools"

    default_loader_methods = {
        "yaml": "load_yaml",
        "ini": "load_ini",
        "json": "load_json",
        "hjson": "load_hjson",
    }
    default_type_extension_patterns = {
        "yaml": [r"ya?ml"],
        "ini": [r"ini", r"conf(?:ig)?", r"cfg"],
        "json": [r"js(?:on)?"],
        "hjson": [r"hjs(?:on)?"],
    }

    available_cfg_types = ["ini", "json"]
    default_ini_style_types = ["ini"]

    if HAS_HJSON:
        available_cfg_types.append("hjson")

    if HAS_YAML:
        available_cfg_types.append("yaml")

    if HAS_TOML:
        default_loader_methods["toml"] = "load_toml"
        default_type_extension_patterns["toml"] = [r"to?ml"]
        available_cfg_types.append("toml")

    re_invalid_stem = re.compile(re.escape(os.sep))

    re_common_prompt_timeout_key = re.compile(
        r"^\s*(?:prompt|console)[_-]*timeout\s*$", re.IGNORECASE
    )

    default_ini_default_section = "/"

    default_logfile = None

    chardet_min_level_confidence = 1.0 / 3

    has_hjson = HAS_HJSON
    has_toml = HAS_TOML
    has_yaml = HAS_YAML

    # -------------------------------------------------------------------------
    def __init__(
        self,
        appname=None,
        verbose=0,
        version=__version__,
        base_dir=None,
        append_appname_to_stems=True,
        config_dir=None,
        additional_stems=None,
        additional_cfgdirs=None,
        encoding=DEFAULT_ENCODING,
        additional_config_file=None,
        use_chardet=True,
        raise_on_error=True,
        ensure_privacy=False,
        initialized=False,
    ):
        """Initialise a BaseMultiConfig object."""
        self._encoding = None
        self._config_dir = None
        self._additional_config_file = None
        self._cfgfiles_collected = False
        self._ini_allow_no_value = False
        self._ini_delimiters = None
        self._ini_comment_prefixes = None
        self._ini_inline_comment_prefixes = None
        self._ini_extended_interpolation = False
        self._ini_strict = True
        self._ini_empty_lines_in_values = True
        self._use_chardet = to_bool(use_chardet)
        self._raise_on_error = to_bool(raise_on_error)
        self._was_read = False
        self._ensure_privacy = to_bool(ensure_privacy)
        self._logfile = self.default_logfile
        self._prompt_timeout = None

        self.cfg = {}
        self.ext_loader = {}
        self.ext_re = {}
        self.configs = {}
        self.configs_raw = {}
        self.config_dirs = []
        self.config_files = []
        self.config_file_methods = {}
        self.stems = copy.copy(self.default_stems)
        self.ini_style_types = []
        self.ext_patterns = {}

        super(BaseMultiConfig, self).__init__(
            appname=appname,
            verbose=verbose,
            version=version,
            base_dir=base_dir,
            initialized=False,
        )

        if self.verbose > 1:
            if not HAS_YAML:
                LOG.debug(_("{} configuration is not supported.").format("Yaml"))
            if not HAS_HJSON:
                LOG.debug(_("{} configuration is not supported.").format("HJson"))
            if not HAS_TOML:
                LOG.debug(_("{} configuration is not supported.").format("Toml"))

        if encoding:
            self.encoding = encoding
        else:
            self.encoding = self.default_encoding

        if config_dir:
            self.config_dir = config_dir
        else:
            self.config_dir = self.default_config_dir

        self._init_config_dirs(additional_cfgdirs)
        self._init_stems(append_appname_to_stems, additional_stems)
        self._init_types()

        self.additional_config_file = additional_config_file

        if initialized:
            self.initialized = True

    # -------------------------------------------------------------------------
    @property
    def encoding(self):
        """Return the default encoding used to read config files."""
        return self._encoding

    @encoding.setter
    def encoding(self, value):
        if not isinstance(value, str):
            msg = _(
                "Encoding {v!r} must be a {s!r} object, " "but is a {c!r} object instead."
            ).format(v=value, s="str", c=value.__class__.__name__)
            raise TypeError(msg)

        encoder = codecs.lookup(value)
        self._encoding = encoder.name

    # -------------------------------------------------------------------------
    @property
    def additional_config_file(self):
        """Return an additional configuration file."""
        return self._additional_config_file

    @additional_config_file.setter
    def additional_config_file(self, value):
        if value is None:
            self._additional_config_file = None
            return

        cfg_file = Path(value)
        if not cfg_file.exists():
            msg = _("Additional config file {!r} does not exists.")
            if self.raise_on_error:
                raise MultiConfigError(msg.format(str(cfg_file)))
            LOG.error(msg.format(str(cfg_file)))
            return

        if not cfg_file.is_file():
            msg = _("Configuration file {!r} exists, but is not a regular file.")
            if self.raise_on_error:
                raise MultiConfigError(msg.format(str(cfg_file)))
            LOG.error(msg.format(str(cfg_file)))
            return

        if not os.access(cfg_file, os.R_OK):
            msg = _("Configuration file {!r} is not readable.")
            if self.raise_on_error:
                raise MultiConfigError(msg.format(str(cfg_file)))
            LOG.error(msg.format(str(cfg_file)))
            return

        cfg_file = cfg_file.resolve()
        self._additional_config_file = cfg_file

    # -------------------------------------------------------------------------
    @property
    def config_dir(self):
        """Return the config directory.

        This directory contains the configuration relative to different paths.
        """
        return self._config_dir

    @config_dir.setter
    def config_dir(self, value):
        if value is None:
            raise TypeError(_("A configuration directory may not be None."))
        cdir = pathlib.Path(value)
        if cdir.is_absolute():
            msg = _("Configuration directory {!r} may not be absolute.").format(str(cdir))
            raise MultiConfigError(msg)
        self._config_dir = cdir

    # -------------------------------------------------------------------------
    @property
    def logfile(self):
        """Return a possible log file.

        This file can be used as a FileAppender target in logging.
        """
        return self._logfile

    @logfile.setter
    def logfile(self, value):
        if value is None:
            self._logfile = None
            return
        self._logfile = Path(value)

    # -------------------------------------------------------------------------
    @property
    def prompt_timeout(self):
        """Return the timeout in seconds for waiting for an answer on a prompt."""
        return getattr(self, "_prompt_timeout", None)

    # -------------------------------------------------------------------------
    @property
    def use_chardet(self):
        """Return whether the chardet module should be used.

        Use the chardet module to detect the character set of a config file.
        """
        return self._use_chardet

    # -------------------------------------------------------------------------
    @property
    def cfgfiles_collected(self):
        """Flag, whether the configuration files were collected."""
        return self._cfgfiles_collected

    # -------------------------------------------------------------------------
    @property
    def was_read(self):
        """Flag, whether the configuration files were read."""
        return self._was_read

    # -------------------------------------------------------------------------
    @property
    def ini_allow_no_value(self):
        """Return whether keys without values in ini-files are accepted."""
        return self._ini_allow_no_value

    @ini_allow_no_value.setter
    def ini_allow_no_value(self, value):
        self._ini_allow_no_value = to_bool(value)

    # -------------------------------------------------------------------------
    @property
    def ini_delimiters(self):
        """Reurn delimiters of ini-files.

        Delimiters are substrings that delimit keys from values within a section
        in ini-files.
        """
        return self._ini_delimiters

    @ini_delimiters.setter
    def ini_delimiters(self, value):
        if not value:
            self._ini_delimiters = None
            return
        if isinstance(value, str):
            self._ini_delimiters = []
            for character in value:
                self._ini_delimiters.append(character)
            return
        if is_sequence(value):
            self._ini_delimiters = copy.copy(value)
            return
        msg = _("Cannot use {!r} as delimiters for ini-files.").format(value)
        raise TypeError(msg)

    # -------------------------------------------------------------------------
    @property
    def ini_comment_prefixes(self):
        """Return prefixes for comment lines in ini-files."""
        return self._ini_comment_prefixes

    @ini_comment_prefixes.setter
    def ini_comment_prefixes(self, value):
        if not value:
            self._ini_comment_prefixes = None
            return
        if isinstance(value, str):
            self._ini_comment_prefixes = []
            for character in value:
                self._ini_comment_prefixes.append(character)
            return
        if is_sequence(value):
            self._ini_comment_prefixes = copy.copy(value)
            return
        msg = _("Cannot use {!r} as comment prefixes for ini-files.").format(value)
        raise TypeError(msg)

    # -------------------------------------------------------------------------
    @property
    def ini_inline_comment_prefixes(self):
        """Return inline prefixes for comment lines in ini-files."""
        return self._ini_inline_comment_prefixes

    @ini_inline_comment_prefixes.setter
    def ini_inline_comment_prefixes(self, value):
        if not value:
            self._ini_inline_comment_prefixes = None
            return
        if isinstance(value, str):
            self._ini_inline_comment_prefixes = []
            for character in value:
                self._ini_inline_comment_prefixes.append(character)
            return
        if is_sequence(value):
            self._ini_inline_comment_prefixes = copy.copy(value)
            return
        msg = _("Cannot use {!r} as inline comment prefixes for ini-files.").format(value)
        raise TypeError(msg)

    # -------------------------------------------------------------------------
    @property
    def ini_extended_interpolation(self):
        """Use ExtendedInterpolation for interpolation of ini-files.

        Use it instead of BasicInterpolation.
        """
        return self._ini_extended_interpolation

    @ini_extended_interpolation.setter
    def ini_extended_interpolation(self, value):
        self._ini_extended_interpolation = to_bool(value)

    # -------------------------------------------------------------------------
    @property
    def ini_strict(self):
        """Return the strictness of ini-files.

        The ini-parser will not allow for any section or option duplicates while
        reading from a single source.
        """
        return self._ini_strict

    @ini_strict.setter
    def ini_strict(self, value):
        self._ini_strict = to_bool(value)

    # -------------------------------------------------------------------------
    @property
    def ini_empty_lines_in_values(self):
        """Return the possibility of multi-line values in ini-files.

        May values can span multiple lines as long as they are indented more thans
        the key that holds them in ini-files.
        """
        return self._ini_empty_lines_in_values

    @ini_empty_lines_in_values.setter
    def ini_empty_lines_in_values(self, value):
        self._ini_empty_lines_in_values = to_bool(value)

    # -------------------------------------------------------------------------
    @property
    def raise_on_error(self):
        """Accept keys without values in ini-files."""
        return self._raise_on_error

    @raise_on_error.setter
    def raise_on_error(self, value):
        self._raise_on_error = to_bool(value)

    # -------------------------------------------------------------------------
    @property
    def ensure_privacy(self):
        """Return the need for privacy of the config files.

        If True, then all found config files, which are not located below /etc,
        must not readable for others or the group (mode 0400 or 0600).
        """
        return self._ensure_privacy

    @ensure_privacy.setter
    def ensure_privacy(self, value):
        self._ensure_privacy = to_bool(value)

    # -------------------------------------------------------------------------
    def as_dict(self, short=True):
        """
        Transform the elements of the object into a dict.

        @param short: don't include local properties in resulting dict.
        @type short: bool

        @return: structure as dict
        @rtype:  dict
        """
        res = super(BaseMultiConfig, self).as_dict(short=short)
        res["default_encoding"] = self.default_encoding
        res["default_stems"] = self.default_stems
        res["default_config_dir"] = self.default_config_dir
        res["default_loader_methods"] = self.default_loader_methods
        res["default_type_extension_patterns"] = self.default_type_extension_patterns
        res["default_ini_style_types"] = self.default_ini_style_types
        res["chardet_min_level_confidence"] = self.chardet_min_level_confidence
        res["available_cfg_types"] = self.available_cfg_types
        res["encoding"] = self.encoding
        res["config_dir"] = self.config_dir
        res["additional_config_file"] = self.additional_config_file
        res["cfgfiles_collected"] = self.cfgfiles_collected
        res["was_read"] = self.was_read
        res["ini_allow_no_value"] = self.ini_allow_no_value
        res["ini_delimiters"] = self.ini_delimiters
        res["ini_comment_prefixes"] = self.ini_comment_prefixes
        res["ini_inline_comment_prefixes"] = self.ini_inline_comment_prefixes
        res["ini_extended_interpolation"] = self.ini_extended_interpolation
        res["ini_strict"] = self.ini_strict
        res["raise_on_error"] = self.raise_on_error
        res["has_hjson"] = self.has_hjson
        res["has_toml"] = self.has_toml
        res["has_yaml"] = self.has_yaml
        res["use_chardet"] = self.use_chardet
        res["ensure_privacy"] = self.ensure_privacy
        res["logfile"] = self.logfile
        res["prompt_timeout"] = self.prompt_timeout

        return res

    # -------------------------------------------------------------------------
    @classmethod
    def is_venv(cls):
        """Return whther application is running inside a virtual environment."""
        if hasattr(sys, "real_prefix"):
            return True
        return hasattr(sys, "base_prefix") and sys.base_prefix != sys.prefix

    # -------------------------------------------------------------------------
    @classmethod
    def valid_stem(cls, stem):
        """Check whether the given stem is a valid file name stem (whithout a path separator)."""
        if cls.re_invalid_stem.search(stem):
            return False
        return True

    # -------------------------------------------------------------------------
    def _init_config_dirs(self, additional_cfgdirs=None):
        """Create the list of possible configuration directories."""
        self.config_dirs = []

        # Insert in this list possible paths in decreasing priority

        # Exceptionally given additional config directory or directories
        if additional_cfgdirs:
            if is_sequence(additional_cfgdirs):
                for item in additional_cfgdirs:
                    path = Path(item)
                    if path not in self.config_dirs:
                        self.config_dirs.append(path)
            else:
                path = Path(additional_cfgdirs)
                self.config_dirs.append(Path(additional_cfgdirs))

        # Current working directory
        path = Path.cwd()
        if path not in self.config_dirs:
            self.config_dirs.append(path)

        # The base directory itselv (whatever it is)
        path = self.base_dir
        if path not in self.config_dirs:
            self.config_dirs.append(path)

        # ${base_dir}/etc
        path = self.base_dir / "etc"
        if path not in self.config_dirs:
            self.config_dirs.append(path)

        # ${current_working_directory}/etc
        path = Path.cwd() / "etc"
        if path not in self.config_dirs:
            self.config_dirs.append(path)

        # ${virtual_env_directory}/etc
        if self.is_venv():
            path = Path(sys.prefix) / "etc"
            if path not in self.config_dirs:
                self.config_dirs.append(path)

        # ${XDG_CONFIG_HOME}/${config_dir}
        xdg_dir = os.environ.get("XDG_CONFIG_HOME", None)
        if xdg_dir:
            path = Path(xdg_dir) / self.config_dir
        else:
            path = Path("~/.config").expanduser() / self.config_dir
        if path not in self.config_dirs:
            self.config_dirs.append(path)

        # All directories in $XDG_CONFIG_DIRS, appended by ${config_dir}
        xdg_dirs = os.environ.get("XDG_CONFIG_DIRS", None)
        if xdg_dirs:
            xdg_dirs = [Path(x) for x in xdg_dirs.split(os.pathsep)]
            for path in xdg_dirs:
                path = path / self.config_dir
                if path not in self.config_dirs:
                    self.config_dirs.append(path)

        # last, but not least /etc/${config_dir}
        path = Path("/etc") / self.config_dir
        if path not in self.config_dirs:
            self.config_dirs.append(path)

        # And now revert the list, so the lowest prioritized dirs come first,
        # and the highest prioritized dir comes at last
        self.config_dirs.reverse()

    # -------------------------------------------------------------------------
    def _init_stems(self, append_appname_to_stems, additional_stems=None):

        self.stems = copy.copy(self.default_stems)

        if additional_stems:
            if is_sequence(additional_stems):
                for stem in additional_stems:
                    if not isinstance(stem, (six.string_types, six.binary_type, Path)):
                        msg = _("Stem {!r} is not a String type.").format(stem)
                        raise TypeError(msg)
                    s = str(to_str(stem))
                    if not self.valid_stem(s):
                        msg = _("File name stem {!r} is invalid.").format(s)
                        raise ValueError(msg)
                    if s not in self.stems:
                        self.stems.append(s)
            else:
                if not isinstance(additional_stems, (six.string_types, six.binary_type, Path)):
                    msg = _("Stem {!r} is not a String type.").format(additional_stems)
                    raise TypeError(msg)
                s = str(to_str(additional_stems))
                if not self.valid_stem(s):
                    msg = _("File name stem {!r} is invalid.").format(s)
                    raise ValueError(msg)
                if s not in self.stems:
                    self.stems.append(s)

        if not self.stems or append_appname_to_stems:
            if not self.valid_stem(self.appname):
                msg = _("File name stem {!r} is invalid.").format(self.appname)
                raise ValueError(msg)
            if self.appname not in self.stems:
                self.stems.append(self.appname)

    # -------------------------------------------------------------------------
    def append_stem(self, stem):
        """Append the given stem to the list of basename stems."""
        if self.verbose > 2:
            LOG.debug("Appending basename stem {!r} ...".format(stem))

        stems = []

        for st in self.stems:
            if st != stem:
                stems.append(st)

        stems.append(stem)
        self.stems = stems

    # -------------------------------------------------------------------------
    def add_stem(self, stem):
        """
        Append the given stem to the list of basename stems.

        This is a wrapper method for append_stem().
        """
        self.append_stem(stem)

    # -------------------------------------------------------------------------
    def prepend_stem(self, stem):
        """Put the given stem to the begin of the list of basename stems."""
        if self.verbose > 2:
            LOG.debug("Prepending basename stem {!r} ...".format(stem))

        stems = [stem]

        for st in self.stems:
            if st != stem:
                stems.append(st)

        self.stems = stems

    # -------------------------------------------------------------------------
    def _init_types(self):
        """Initialize configuration types and their assigned file extensions."""
        invalid_msg = _("Invalid configuration type {t!r} - not found in {w!r}.")

        for cfg_type in self.available_cfg_types:

            if cfg_type not in self.default_loader_methods:
                msg = invalid_msg.format(t=cfg_type, w="default_loader_methods")
                raise RuntimeError(msg)
            if cfg_type not in self.default_type_extension_patterns:
                msg = invalid_msg.format(t=cfg_type, w="default_type_extension_patterns")
                raise RuntimeError(msg)

            method = self.default_loader_methods[cfg_type]
            for pattern in self.default_type_extension_patterns[cfg_type]:
                ini_style = False
                if cfg_type in self.default_ini_style_types:
                    ini_style = True
                self.assign_extension(cfg_type, pattern, method, ini_style)

    # -------------------------------------------------------------------------
    def assign_extension(self, type_name, ext_pattern, loader_method_name, ini_style=None):
        """Assign a file extension to a cofiguration type."""
        type_name = type_name.lower()
        if type_name not in self.available_cfg_types:
            self.available_cfg_types.append(type_name)
        if type_name not in self.ext_patterns:
            self.ext_patterns[type_name] = []
        self.ext_patterns[type_name].append(ext_pattern)
        self.ext_loader[ext_pattern] = loader_method_name
        self.ext_re[ext_pattern] = re.compile(r"\." + ext_pattern + r"$", re.IGNORECASE)
        if ini_style is not None:
            if ini_style:
                if ext_pattern not in self.ini_style_types:
                    self.ini_style_types.append(ext_pattern)
            else:
                if ext_pattern in self.ini_style_types:
                    self.ini_style_types.remove(ext_pattern)

    # -------------------------------------------------------------------------
    def read(self):
        """Read all collected config files and save their configuration."""
        if not self.cfgfiles_collected:
            self.collect_config_files()

        cfg_handler = AnyConfigHandler(
            appname=self.appname,
            base_dir=self.base_dir,
            encoding=self.encoding,
            raise_on_error=True,
            use_chardet=True,
            verbose=self.verbose,
        )

        self.cfg = {}
        for cfg_file in self.config_files:

            if self.verbose:
                LOG.info(_("Reading configuration file {!r} ...").format(str(cfg_file)))

            (cfg_type, config) = cfg_handler.load_file(cfg_file)

            if self.verbose > 3:
                msg = _("Read config from {fn!r}:").format(fn=str(cfg_file))
                msg += "\n" + pp(config)
                LOG.debug(msg)
            if config and config.keys():
                self.configs_raw[str(cfg_file)] = config
                self.cfg = merge_structure(self.cfg, config)
            else:
                self.configs_raw[str(cfg_file)] = None

        self._was_read = True
        if self.verbose > 2:
            LOG.debug(_("Read merged config:") + "\n" + pp(self.cfg))

    # -------------------------------------------------------------------------
    def eval(self):  # noqa: A003
        """Evaluate configuration and store it in object properties."""
        if not self.was_read:
            msg = _("Evaluation of configuration could only be happen after reading it.")
            raise RuntimeError(msg)

        for section_name in self.cfg.keys():

            if section_name.lower() in ("default", "global", "common"):
                self.eval_global_section(section_name)
                continue
            self.eval_section(section_name)

    # -------------------------------------------------------------------------
    def eval_global_section(self, section_name):
        """Evaluate section [global] of configuration.

        May be overridden in descendant classes.
        """
        if self.verbose > 1:
            LOG.debug(_("Checking config section {!r} ...").format(section_name))

        max_timeout = HandlingObject.max_prompt_timeout
        invalid_msg = _("Invalid value {val!r} in section {sec!r} for console timeout.")

        config = self.cfg[section_name]
        for key in config.keys():
            value = config[key]
            if key.lower() == "verbose":
                val = 0
                if value is None:
                    pass
                elif isinstance(value, bool):
                    if value:
                        val = 1
                else:
                    val = int(value)
                if val > self.verbose:
                    self.verbose = val
                continue

            if self.re_common_prompt_timeout_key.match(key):
                try:
                    timeout = int(value)
                except (ValueError, TypeError) as e:
                    msg = invalid_msg.format(val=value, sec=section_name)
                    msg += " " + str(e)
                    LOG.error(msg)
                    continue
                if timeout <= 0 or timeout > max_timeout:
                    msg = invalid_msg.format(val=value, sec=section_name)
                    msg += " " + _(
                        "A timeout must be greater than zero and less or equal to {}."
                    ).format(max_timeout)
                    LOG.error(msg)
                    continue
                self._prompt_timeout = timeout
                continue

            if key.lower() in ("logfile", "log-file", "log"):
                self.logfile = value
                continue

    # -------------------------------------------------------------------------
    def eval_section(self, section_name):
        """Evaluate section with given name of configuration.

        Should be overridden in descendant classes.
        """
        pass

    # -------------------------------------------------------------------------
    def collect_config_files(self):
        """Collect all appropriate config file from different directories."""
        LOG.debug(_("Collecting all configuration files."))

        self.config_files = []
        self.config_file_pattern = {}

        for cfg_dir in self.config_dirs:
            if self.verbose > 1:
                msg = _("Discovering config directory {!r} ...").format(str(cfg_dir))
                LOG.debug(msg)
            self._eval_config_dir(cfg_dir)

        self._set_additional_file(self.additional_config_file)

        self.check_privacy()

        if self.verbose > 2:
            LOG.debug(_("Collected config files:") + "\n" + pp(self.config_files))

        self._cfgfiles_collected = True

    # -------------------------------------------------------------------------
    def check_privacy(self):
        """Check the permissions of the given config file.

        If it  is not located below /etc and public visible, then raise a MultiConfigError.
        """
        if not self.ensure_privacy:
            return

        LOG.debug(_("Checking permissions of config files ..."))

        def is_relative_to_etc(cfile):
            try:
                rel = cfile.relative_to("/etc")  # noqa
                return True
            except ValueError:
                return False

        for cfg_file in self.config_files:

            # if cfg_file.is_relative_to('/etc'):
            if is_relative_to_etc(cfg_file):
                continue

            if self.verbose > 1:
                LOG.debug(_("Checking permissions of {!r} ...").format(str(cfg_file)))

            mode = cfg_file.stat().st_mode
            if self.verbose > 2:
                msg = _("Found file permissions of {fn!r}: {mode:04o}")
                LOG.debug(msg.format(fn=str(cfg_file), mode=mode))
            if (mode & stat.S_IRGRP) or (mode & stat.S_IROTH):
                msg = _("File {fn!r} is readable by group or by others, found mode {mode:04o}.")
                if self.raise_on_error:
                    raise MultiConfigError(msg.format(fn=str(cfg_file), mode=mode))
                LOG.error(msg.format(fn=str(cfg_file), mode=mode))

    # -------------------------------------------------------------------------
    def _eval_config_dir(self, cfg_dir):

        file_list = []
        for found_file in cfg_dir.glob("*"):
            file_list.append(found_file)

        avail_dir_names = []
        avail_file_names = []

        for stem in self.stems:

            avail_dir_names.append(cfg_dir / (stem + ".d"))

            for type_name in self.available_cfg_types:
                for ext_pattern in self.ext_patterns[type_name]:
                    base_name_pattern = stem + "." + ext_pattern
                    avail_file_names.append(str(cfg_dir / base_name_pattern))

        if self.verbose > 2:
            msg = _("Possible usable config directories:") + "\n" + pp(avail_dir_names)
            LOG.debug(msg)
            msg = _("Possible usable config files:") + "\n" + pp(avail_file_names)
            LOG.debug(msg)

        for fn in file_list:

            if fn.is_dir():
                if fn in avail_dir_names:
                    self._eval_whole_dir(fn)
                    continue
                if self.verbose > 2:
                    msg = _("Path {!r} is a unusable directory.").format(str(fn))
                    LOG.debug(msg)
                continue

            if not fn.is_file():
                if self.verbose > 2:
                    msg = _("Path {!r} is not a regular file.").format(str(fn))
                    LOG.debug(msg)
                continue

            found_file = False
            for file_pattern in avail_file_names:
                if re.match(file_pattern, str(fn)):
                    found_file = True
                    break

            if found_file:
                file_info = self._get_file_type(fn, raise_on_error=False)
                if file_info is None:
                    if self.verbose > 2:
                        msg = _("File {!r} is not useable.").format(str(fn))
                        LOG.debug(msg)
                    continue
                if self.verbose > 1:
                    msg = _("Got file info for {!r}:").format(str(fn)) + "\n" + pp(file_info)
                    LOG.debug(msg)
                type_name = file_info["type_name"]
                self.append_config_file(
                    fn, type_name=file_info["type_name"], method=file_info["method"]
                )

            elif self.verbose > 2:
                msg = _("File {!r} is not useable.").format(str(fn))
                LOG.debug(msg)

    # -------------------------------------------------------------------------
    def _get_file_type(self, fn, raise_on_error=None):

        if self.verbose > 1:
            msg = _("Trying to detect file type of file {!r}.")
            LOG.debug(msg.format(str(fn)))

        if raise_on_error is None:
            raise_on_error = self.raise_on_error

        for type_name in self.available_cfg_types:
            for ext_pattern in self.ext_patterns[type_name]:

                pat = r"\." + ext_pattern + r"$"
                if self.verbose > 3:
                    msg = _("Checking file {fn!r} for pattern {pat!r}.")
                    LOG.debug(msg.format(fn=fn.name, pat=pat))

                if re.search(pat, fn.name, re.IGNORECASE):
                    method = self.ext_loader[ext_pattern]
                    if self.verbose > 1:
                        msg = _("Found config file {fi!r}, loader method {m!r}.")
                        LOG.debug(msg.format(fi=str(fn), m=method))
                    return {"type_name": type_name, "method": method}

        msg = _(
            "Did not found file type of config file {fn!r}. " "Available config types are: {list}."
        ).format(fn=str(fn), list=format_list(self.available_cfg_types))
        if raise_on_error:
            raise MultiConfigError(msg)
        LOG.debug(msg)

        return None

    # -------------------------------------------------------------------------
    def add_config_file(
        self, filename, prepend=False, type_name=None, method=None, raise_on_error=None
    ):
        """Append or prepend a file to the list of config files to use."""
        fn = Path(filename)

        if raise_on_error is None:
            raise_on_error = self.raise_on_error

        if self.verbose > 3:
            msg = _("Checking, whether {!r} is a possible config file.").format(str(fn))
            LOG.debug(msg)

        if not fn.exists():
            msg = _("File {!r} does not exists.").format(str(fn))
            if raise_on_error:
                raise MultiConfigError(msg)
            if self.verbose > 2:
                LOG.debug(msg)
            return False

        if not fn.is_file():
            msg = _("Path {!r} is not a regular file.").format(str(fn))
            if raise_on_error:
                raise MultiConfigError(msg)
            if self.verbose > 2:
                LOG.debug(msg)
            return False

        if type_name is None or method is None:
            file_info = self._get_file_type(fn, raise_on_error=raise_on_error)
            if file_info is None:
                return False
            if self.verbose > 1:
                msg = _("Got file info for {!r}:").format(str(fn)) + "\n" + pp(file_info)
                LOG.debug(msg)
            type_name = file_info["type_name"]
            method = file_info["method"]

        if fn in self.config_files:
            self.config_files.remove(fn)
        if prepend:
            msg = _("Prepending {!r} to config files.").format(str(fn))
            self.config_files.insert(0, fn)
        else:
            msg = _("Appending {!r} to config files.").format(str(fn))
            self.config_files.append(fn)
        if self.verbose > 1:
            LOG.debug(msg)
            msg = _("Loading method of {fn!r} is: {m!r}.").format(fn=str(fn), m=method)
            LOG.debug(msg)
        self.config_file_methods[fn] = method

        return True

    # -------------------------------------------------------------------------
    def append_config_file(self, filename, type_name=None, method=None, raise_on_error=None):
        """Append a file to the list of config files to use."""
        if self.verbose > 1:
            msg = _("Trying to append file {!r} to the list of config files ...").format(
                str(filename)
            )
            LOG.debug(msg)
        return self.add_config_file(
            filename=filename, type_name=type_name, method=method, raise_on_error=raise_on_error
        )

    # -------------------------------------------------------------------------
    def prepend_config_file(self, filename, type_name=None, method=None, raise_on_error=None):
        """Prepend a file to the list of config files to use."""
        if self.verbose > 1:
            msg = _("Trying to prepend file {!r} to the list of config files ...").format(
                str(filename)
            )
            LOG.debug(msg)
        return self.add_config_file(
            filename=filename,
            prepend=True,
            type_name=type_name,
            method=method,
            raise_on_error=raise_on_error,
        )

    # -------------------------------------------------------------------------
    def _set_additional_file(self, cfg_file):

        if not cfg_file:
            return

        if self.verbose > 1:
            msg = _("Trying to add additional config file {!r}.")
            LOG.debug(msg.format(str(cfg_file)))

        self.append_config_file(cfg_file)

    # -------------------------------------------------------------------------
    def _eval_whole_dir(self, dirname):
        """Take all possible config files in this directory independend of the filename stem."""
        if self.verbose > 1:
            msg = _("Checking directory {!r} for all config files ...").format(str(dirname))
            LOG.debug(msg)

        for found_file in dirname.glob("*"):

            if self.verbose > 1:
                msg = _("Checking {!r} as a possible config file.").format(str(found_file))
                LOG.debug(msg)

            if not found_file.is_file():
                if self.verbose > 1:
                    msg = _("Path {!r} is not a regular file.").format(str(found_file))
                    LOG.debug(msg)
                continue

            file_info = self._get_file_type(found_file, raise_on_error=False)
            if file_info is None:
                if self.verbose > 1:
                    msg = _("File {!r} is not useable.").format(str(found_file))
                    LOG.debug(msg)
                continue
            if self.verbose > 1:
                msg = _("Got file info for {!r}:").format(str(found_file)) + "\n" + pp(file_info)
                LOG.debug(msg)
            method = file_info["method"]

            self.config_files.append(found_file)
            self.config_file_methods[found_file] = method


# =============================================================================

if __name__ == "__main__":

    pass

# =============================================================================

# vim: tabstop=4 expandtab shiftwidth=4 softtabstop=4 list
