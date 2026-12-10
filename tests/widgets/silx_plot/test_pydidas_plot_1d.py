# This file is part of pydidas.
#
# Copyright 2026, Helmholtz-Zentrum Hereon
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

"""Tests for PydidasPlot1D."""

__author__ = "Malte Storm"
__copyright__ = "Copyright 2026, Helmholtz-Zentrum Hereon"
__license__ = "GPL-3.0-only"
__maintainer__ = "Malte Storm"
__status__ = "Production"


import numpy as np
import pytest

from pydidas.core import Dataset, UserConfigError
from pydidas.widgets.silx_plot.pydidas_plot1d import PydidasPlot1D


### This fixture was written by an AI tool
@pytest.fixture
def text_data_1d() -> Dataset:
    return Dataset(np.array(["a", "b", "c", "d"]))


### This fixture was written by an AI tool
@pytest.fixture
def plot1d(qapp):
    _plot = PydidasPlot1D()
    yield _plot
    _plot.close()


### This test was written by an AI tool
@pytest.mark.gui
@pytest.mark.parametrize(
    "method", ["plot_data", "plot_pydidas_dataset", "display_data"]
)
def test__setting_w_text_data_raises(plot1d, text_data_1d, method):
    with pytest.raises(UserConfigError):
        getattr(plot1d, method)(text_data_1d)


### This test was written by an AI tool
@pytest.mark.gui
def test__text_numpy_array_raises(plot1d):
    with pytest.raises(UserConfigError):
        plot1d.plot_data(np.array(["a", "b", "c"]))


### This test was written by an AI tool
@pytest.mark.gui
@pytest.mark.parametrize("values", [["a", "b", "c"], [b"a", b"b", b"c"]])
def test__variable_length_text_object_array_raises(plot1d, values):
    with pytest.raises(UserConfigError):
        plot1d.plot_data(np.array(values, dtype=object))


### This test was written by an AI tool
@pytest.mark.gui
def test__numeric_data_still_plots(plot1d):
    plot1d.plot_pydidas_dataset(Dataset(np.arange(4.0)))
    assert len(plot1d.getAllCurves()) == 1


if __name__ == "__main__":
    pytest.main([__file__])
