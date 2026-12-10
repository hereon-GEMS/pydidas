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

"""Tests for PydidasPlot2D."""

__author__ = "Malte Storm"
__copyright__ = "Copyright 2026, Helmholtz-Zentrum Hereon"
__license__ = "GPL-3.0-only"
__maintainer__ = "Malte Storm"
__status__ = "Production"


import numpy as np
import pytest

from pydidas.core import Dataset, UserConfigError
from pydidas.widgets.silx_plot.pydidas_plot2d import PydidasPlot2D


### This fixture was written by an AI tool
@pytest.fixture
def text_data_2d() -> Dataset:
    return Dataset(np.array([["a", "b", "c"], ["d", "e", "f"]]))


### This fixture was written by an AI tool
@pytest.fixture
def plot2d(qapp):
    _plot = PydidasPlot2D()
    yield _plot
    _plot.close()


### This test was written by an AI tool
@pytest.mark.gui
@pytest.mark.parametrize("method", ["addImage", "plot_pydidas_dataset", "display_data"])
def test_plot2d__text_data_raises(plot2d, text_data_2d, method):
    with pytest.raises(UserConfigError):
        getattr(plot2d, method)(text_data_2d)


### This test was written by an AI tool
@pytest.mark.gui
def test_plot2d__text_numpy_array_raises(plot2d):
    with pytest.raises(UserConfigError):
        plot2d.addImage(np.array([["a", "b"], ["c", "d"]]))


### This test was written by an AI tool
@pytest.mark.gui
@pytest.mark.parametrize("values", [["a", "bb"], [b"a", b"bb"]])
def test_plot2d__variable_length_text_object_array_raises(plot2d, values):
    _data = np.empty((2, 2), dtype=object)
    _data.flat[:] = values * 2
    with pytest.raises(UserConfigError):
        plot2d.addImage(_data)


### This test was written by an AI tool
@pytest.mark.gui
def test_plot2d__numeric_data_still_plots(plot2d):
    plot2d.addImage(Dataset(np.arange(6.0).reshape(2, 3)))
    assert plot2d.getImage() is not None


if __name__ == "__main__":
    pytest.main([__file__])
