# This file is part of pydidas.
#
# Copyright 2023 - 2026, Helmholtz-Zentrum Hereon
# SPDX-License-Identifier: GPL-3.0-only
#
# pydidas is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 3 as
# published by the Free Software Foundation.
#
# Pydidas is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with Pydidas. If not, see <http://www.gnu.org/licenses/>.

"""
The get_documentation_targets module includes functions to get the directories or
URLs for the documentation.
"""

__author__ = "Malte Storm"
__copyright__ = "Copyright 2023 - 2026, Helmholtz-Zentrum Hereon"
__license__ = "GPL-3.0-only"
__maintainer__ = "Malte Storm"
__status__ = "Production"
__all__ = [
    "check_documentation",
    "configure_pyFAI",
    "initialize_qsetting_values",
]


import logging
import multiprocessing as mp
import os
import re
import sys
import warnings
from pathlib import Path

from qtpy import QtCore
from qtpy.QtCore import QStandardPaths

from pydidas.core import constants, get_generic_parameter
from pydidas.core.utils import sphinx_html
from pydidas.version import VERSION


def check_documentation():
    """
    Check whether the sphinx documentation has been built and build it if it has not
    """
    if not sphinx_html.check_sphinx_html_docs() and "--no-sphinx" not in sys.argv:
        sphinx_html.run_sphinx_html_build()


def check_python_version():
    """Check if the current Python version is 3.11 and show a warning if so."""
    if sys.version_info[:2] == (3, 11):
        print(
            "==================================================\n"
            "Warning: You are using Python 3.11.\n"
            "--------------------------------------------------\n"
            "Python 3.11 nears its end of life and pydidas will\n"
            "drop support for Python 3.11 in the near future.\n\n"
            "Please update to a newer version of Python\n"
            "(Python 3.12 to Python 3.14) as soon as possible to\n"
            "ensure continued support and compatibility.\n"
            "==================================================\n"
        )



def configure_pyFAI():
    """
    Configure pyFAI to be used with pydidas.
    """
    # Set the mp start method to spawn to prevent issues as described here
    # https://github.com/silx-kit/pyFAI/issues/1652
    if mp.get_start_method() != "spawn":
        try:
            mp.set_start_method("spawn", force=True)
        except RuntimeError:
            warnings.warn(
                "Could not set the multiprocessing Process startup method to 'spawn'. "
                "Multiprocessing with OpenGL will not work in Unix-based systems. "
                "To solve this issue, restart the kernel and import pydidas before "
                "starting any multiprocessing."
            )
    for _key in [QStandardPaths.AppDataLocation, QStandardPaths.ConfigLocation]:
        _path = Path(QStandardPaths.writableLocation(_key))
        for _directory in [_path, _path.parent, _path.parents[1]]:
            _pyFAI_calib2_config = _directory / "pyfai" / "pyfai-calib2.ini"
            if _pyFAI_calib2_config.is_file():
                _pyFAI_calib2_config.unlink()

    # Disable the pyFAI logging to console
    os.environ["PYFAI_NO_LOGGING"] = "1"
    # Change the pyFAI logging level to ERROR and above:
    pyFAI_azi_logger = logging.getLogger("pyFAI.azimuthalIntegrator")
    pyFAI_azi_logger.setLevel(logging.ERROR)
    pyFAI_logger = logging.getLogger("pyFAI")
    pyFAI_logger.setLevel(logging.ERROR)
    silx_opencl_logger = logging.getLogger("silx.opencl.processing")
    silx_opencl_logger.setLevel(logging.ERROR)


def initialize_qsetting_values():
    """
    Initialize the QSettings values for pydidas.
    """

    # if not existing, initialize all QSettings with the default values from the
    # default Parameters to avoid having "None" keys returned.
    __settings = QtCore.QSettings("Hereon", "pydidas")
    _settings_versions = []
    for _key in __settings.allKeys():
        _key_version = _key.split("/")[0]
        if _key_version not in _settings_versions and re.search(
            r"^[0-9]{2}\.[0-9]{2}\.[0-9]{2}$", _key_version
        ):
            _settings_versions.append(_key.split("/")[0])
    _settings_versions.sort(reverse=True)
    for _prefix, _keys in (
        ("global", constants.QSETTINGS_GLOBAL_KEYS),
        ("user", constants.QSETTINGS_USER_KEYS),
        ("user", constants.QSETTINGS_USER_SPECIAL_KEYS),
    ):
        for _key in _keys:
            _val = __settings.value(f"{VERSION}/{_prefix}/{_key}")
            if _val is None:
                for _version in _settings_versions:
                    _val = __settings.value(f"{_version}/{_prefix}/{_key}")
                    if _val is not None:
                        __settings.setValue(f"{VERSION}/{_prefix}/{_key}", _val)
                        break
            if _val is None:
                _param = get_generic_parameter(_key)
                __settings.setValue(f"{VERSION}/{_prefix}/{_key}", _param.default)
    del __settings
