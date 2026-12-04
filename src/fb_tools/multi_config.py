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
import re
import stat
import sys
from pathlib import Path

# Third party modules
import six

# Own modules
from . import DEFAULT_ENCODING
from .any_config import AnyConfigHandler
from .common import is_sequence, pp, to_str
from .descriptors import BooleanDescriptor
from .descriptors import IntegerDescriptor
from .descriptors import PathDescriptor
from .errors import MultiConfigError
from .handling_obj import DEFAULT_MAX_PROMPT_TIMEOUT
from .handling_obj import HandlingObject
from .merge import merge_structure
from .obj import FbBaseObject
from .xlate import XLATOR

__version__ = "3.1.0"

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

    available_cfg_types = []

    re_invalid_stem = re.compile(re.escape(os.sep))

    re_common_prompt_timeout_key = re.compile(
        r"^\s*(?:prompt|console)[_-]*timeout\s*$", re.IGNORECASE
    )

    default_ini_default_section = "/"

    max_prompt_timeout = DEFAULT_MAX_PROMPT_TIMEOUT

    config_dir = PathDescriptor(
        name="config_dir", not_absolute=True, default_value=default_config_dir
    )

    additional_config_file = PathDescriptor(
        name="additional_config_file",
        must_exists=True,
        filetype="file",
        maybe_none=True,
        readable=True,
        default_value=None,
    )
    use_chardet = BooleanDescriptor(name="use_chardet", default_value=True)
    raise_on_error = BooleanDescriptor(name="raise_on_error", default_value=True)
    ensure_privacy = BooleanDescriptor(name="ensure_privacy", default_value=False)
    cfgfiles_collected = BooleanDescriptor(name="cfgfiles_collected", default_value=False)
    was_read = BooleanDescriptor(name="was_read", default_value=False)

    logfile = PathDescriptor(
        name="logfile", filetype="file", maybe_none=True, writeable=True, default_value=None
    )

    prompt_timeout = IntegerDescriptor(
        name="prompt_timeout",
        lower_limit=0,
        upper_limit=max_prompt_timeout,
        maybe_none=True,
        default_value=None,
    )

    # -------------------------------------------------------------------------
    def __init__(
        self,
        version=__version__,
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
        **kwargs,
    ):
        """Initialise a BaseMultiConfig object."""
        self._encoding = None
        self.use_chardet = use_chardet
        self.raise_on_error = raise_on_error
        self.ensure_privacy = ensure_privacy

        self.cfg = {}
        self.configs = {}
        self.configs_raw = {}
        self.config_dirs = []
        self.config_files = []
        self.config_file_methods = {}
        self.stems = copy.copy(self.default_stems)

        super(BaseMultiConfig, self).__init__(version=version, initialized=False, **kwargs)

        if encoding:
            self.encoding = encoding
        else:
            self.encoding = self.default_encoding

        try:
            if config_dir:
                self.config_dir = config_dir
            else:
                self.config_dir = self.default_config_dir
        except (ValueError, TypeError, PermissionError) as e:
            if self.raise_on_error:
                raise MultiConfigError(str(e))
            LOG.error(str(e))

        self.cfg_handler = AnyConfigHandler(
            appname=self.appname,
            base_dir=self.base_dir,
            encoding=self.encoding,
            raise_on_error=self.raise_on_error,
            use_chardet=self.use_chardet,
            verbose=self.verbose,
        )

        self._init_config_dirs(additional_cfgdirs)
        self._init_stems(append_appname_to_stems, additional_stems)
        self._init_types()

        try:
            self.additional_config_file = additional_config_file
        except (ValueError, TypeError, PermissionError) as e:
            if self.raise_on_error:
                raise MultiConfigError(str(e))
            LOG.error(str(e))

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
        res["available_cfg_types"] = self.available_cfg_types
        res["encoding"] = self.encoding
        res["config_dir"] = self.config_dir
        res["additional_config_file"] = self.additional_config_file
        res["cfgfiles_collected"] = self.cfgfiles_collected
        res["was_read"] = self.was_read
        res["raise_on_error"] = self.raise_on_error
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

        # The base directory itself (whatever it is)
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

        for cfg_type in AnyConfigHandler.supported_read_cfg_types:
            if cfg_type not in AnyConfigHandler.loader_methods:
                msg = invalid_msg.format(t=cfg_type, w="AnyConfigHandler.loader_methods")
                raise RuntimeError(msg)

            if cfg_type not in AnyConfigHandler.type_extension_patterns:
                msg = invalid_msg.format(t=cfg_type, w="AnyConfigHandler.supported_read_cfg_types")
                raise RuntimeError(msg)

            if cfg_type not in self.available_cfg_types:
                self.available_cfg_types.append(cfg_type)

    # -------------------------------------------------------------------------
    def read(self):
        """Read all collected config files and save their configuration."""
        if not self.cfgfiles_collected:
            self.collect_config_files()

        self.cfg = {}
        for cfg_file in self.config_files:

            config_type = self.config_file_methods.get(cfg_file, None)

            if self.verbose:
                msg = _("Reading configuration file {fn!r} of type {t!r} ...").format(
                    fn=str(cfg_file), t=config_type
                )
                LOG.info(msg)

            _cfg_type, config = self.cfg_handler.load_file(cfg_file, config_type)

            if self.verbose > 3:
                msg = _("Read config from {fn!r}:").format(fn=str(cfg_file))
                msg += "\n" + pp(config)
                LOG.debug(msg)
            if config and config.keys():
                self.configs_raw[str(cfg_file)] = config
                self.cfg = merge_structure(self.cfg, config)
            else:
                self.configs_raw[str(cfg_file)] = None

        self.was_read = True
        if self.verbose > 2:
            LOG.debug(_("Read merged config:") + "\n" + pp(self.cfg))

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

        self.cfgfiles_collected = True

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

        total_file_list = []
        for found_file in cfg_dir.glob("*"):
            total_file_list.append(found_file)

        avail_dir_names = []
        file_name_patterns = []

        for stem in self.stems:

            avail_dir_names.append(cfg_dir / (stem + ".d"))

            for type_name in self.available_cfg_types:
                for ext_pattern in AnyConfigHandler.type_extension_patterns[type_name]:
                    base_name_pattern = stem + r"\." + ext_pattern + r"$"
                    file_name_patterns.append(str(cfg_dir / base_name_pattern))

        if self.verbose > 2:
            msg = _("Possible usable config directories:") + "\n" + pp(avail_dir_names)
            LOG.debug(msg)
            msg = _("File name patterns:") + "\n" + pp(file_name_patterns)
            LOG.debug(msg)

        for cur_path in total_file_list:

            if cur_path.is_dir():
                if cur_path in avail_dir_names:
                    self._eval_whole_dir(cur_path)
                    continue
                if self.verbose > 2:
                    msg = _("Path {!r} is an unusable directory.").format(str(cur_path))
                    LOG.debug(msg)
                continue

            if not cur_path.is_file():
                if self.verbose > 2:
                    msg = _("Path {!r} is not a regular file.").format(str(cur_path))
                    LOG.debug(msg)
                continue

            found_file = False
            for file_pattern in file_name_patterns:
                if re.match(file_pattern, str(cur_path)):
                    found_file = True
                    break

            if not found_file:
                if self.verbose > 2:
                    msg = _("File {!r} is not useable.").format(str(cur_path))
                    LOG.debug(msg)
                continue

            config_type = self.cfg_handler.guess_config_type_by_name(
                cur_path, raise_on_error=False
            )
            if config_type is None:
                if self.verbose > 2:
                    msg = _("Got no config type for file {!r}.").format(str(cur_path))
                    LOG.debug(msg)
                continue
            if self.verbose > 1:
                msg = _("Got config type for {p!r}: {ct!r}").format(
                    p=str(cur_path), ct=config_type
                )
                LOG.debug(msg)
            self.append_config_file(cur_path, config_type)

    # -------------------------------------------------------------------------
    def add_config_file(self, cfg_file, config_type, prepend=False, raise_on_error=None):
        """Append or prepend a file to the list of config files to use."""
        cur_path = Path(cfg_file)

        if raise_on_error is None:
            raise_on_error = self.raise_on_error

        if self.verbose > 3:
            msg = _("Checking, whether {!r} is a possible config file.").format(str(cur_path))
            LOG.debug(msg)

        if not cur_path.exists():
            msg = _("File {!r} does not exists.").format(str(cur_path))
            if raise_on_error:
                raise MultiConfigError(msg)
            if self.verbose > 2:
                LOG.debug(msg)
            return False

        if not cur_path.is_file():
            msg = _("Path {!r} is not a regular file.").format(str(cur_path))
            if raise_on_error:
                raise MultiConfigError(msg)
            if self.verbose > 2:
                LOG.debug(msg)
            return False

        if cur_path in self.config_files:
            self.config_files.remove(cur_path)

        if prepend:
            msg = _("Prepending {!r} to config files.").format(str(cur_path))
            self.config_files.insert(0, cur_path)
        else:
            msg = _("Appending {!r} to config files.").format(str(cur_path))
            self.config_files.append(cur_path)
        if self.verbose > 1:
            LOG.debug(msg)

        self.config_file_methods[cur_path] = config_type

        return True

    # -------------------------------------------------------------------------
    def append_config_file(self, cfg_file, config_type=None, raise_on_error=None):
        """Append a file to the list of config files to use."""
        if config_type is None:
            config_type = self.cfg_handler.guess_config_type_by_name(
                cfg_file, raise_on_error=False
            )
            if config_type is None:
                msg = _("Got no config type for file {!r}.").format(str(cfg_file))
                LOG.error(msg)
                return False

        if self.verbose > 1:
            msg = _(
                "Trying to append file {fn!r} of type {t!r} to the list of config files ..."
            ).format(fn=str(cfg_file), t=config_type)
            LOG.debug(msg)
        return self.add_config_file(
            cfg_file=cfg_file, config_type=config_type, raise_on_error=raise_on_error
        )

    # -------------------------------------------------------------------------
    def prepend_config_file(self, cfg_file, config_type=None, raise_on_error=None):
        """Prepend a file to the list of config files to use."""
        if config_type is None:
            config_type = self.cfg_handler.guess_config_type_by_name(
                cfg_file, raise_on_error=False
            )
            if config_type is None:
                msg = _("Got no config type for file {!r}.").format(str(cfg_file))
                LOG.error(msg)
                return False

        if self.verbose > 1:
            msg = _(
                "Trying to prepend file {fn!r} of type {t!r} to the list of config files ..."
            ).format(fn=str(cfg_file), t=config_type)
            LOG.debug(msg)
        return self.add_config_file(
            cfg_file=cfg_file, prepend=True, config_type=config_type, raise_on_error=raise_on_error
        )

    # -------------------------------------------------------------------------
    def _set_additional_file(self, cfg_file):

        if not cfg_file:
            return

        config_type = self.cfg_handler.guess_config_type_by_name(cfg_file, raise_on_error=False)
        if not config_type:
            msg = _("Config file {!r} is not useable, unknown configuration type.").format(
                str(cfg_file)
            )
            if self.raise_on_error:
                raise MultiConfigError(str(msg))
            LOG.error(msg)
            return

        if self.verbose > 1:
            msg = _(
                "Trying to append file {fn!r} of type {t!r} to the list of config files ..."
            ).format(fn=str(cfg_file), t=config_type)
            LOG.debug(msg.format(str(cfg_file)))

        self.append_config_file(cfg_file, config_type)

    # -------------------------------------------------------------------------
    def _eval_whole_dir(self, cur_dir):
        """Take all possible config files in this directory independend of the filename stem."""
        if self.verbose > 1:
            msg = _("Checking directory {!r} for all config files ...").format(str(cur_dir))
            LOG.debug(msg)

        for found_file in cur_dir.glob("*"):

            if self.verbose > 1:
                msg = _("Checking {!r} as a possible config file.").format(str(found_file))
                LOG.debug(msg)

            if not found_file.is_file():
                if self.verbose > 1:
                    msg = _("Path {!r} is not a regular file.").format(str(found_file))
                    LOG.debug(msg)
                continue

            config_type = self.cfg_handler.guess_config_type_by_name(
                found_file, raise_on_error=False
            )
            if not config_type:
                if self.verbose > 1:
                    msg = _("Got no config type for file {!r}.").format(str(found_file))
                    LOG.debug(msg)
                continue

            if self.verbose > 1:
                msg = _(
                    "Trying to append file {fn!r} of type {t!r} to the list of config files ..."
                ).format(fn=str(found_file), t=config_type)
                LOG.debug(msg.format(str(found_file)))

            self.append_config_file(found_file, config_type)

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
                self.prompt_timeout = timeout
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


# =============================================================================

if __name__ == "__main__":

    pass

# =============================================================================

# vim: tabstop=4 expandtab shiftwidth=4 softtabstop=4 list
