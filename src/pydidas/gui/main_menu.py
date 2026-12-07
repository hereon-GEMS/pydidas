# This file is part of pydidas.
#
# Copyright 2024 - 2026, Helmholtz-Zentrum Hereon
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
Module with the MainMenu class which is a subclassed QMainWindow and which
manages the pydidas GUI menu.
"""

__author__ = "Malte Storm"
__copyright__ = "Copyright 2024 - 2026, Helmholtz-Zentrum Hereon"
__license__ = "GPL-3.0-only"
__maintainer__ = "Malte Storm"
__status__ = "Production"
__all__ = ["MainMenu"]


import os
import sys
from pathlib import Path

import yaml
from qtpy import QtCore, QtGui, QtWidgets

from pydidas.contexts import GLOBAL_CONTEXTS
from pydidas.core import PydidasQsettingsMixin, UserConfigError
from pydidas.core.constants import MAIN_MENU_MENU_ACTIONS, PYDIDAS_STANDARD_CONFIG_PATH
from pydidas.core.utils import (
    DOC_HOME_QURL,
    doc_path_for_gui_manual,
    doc_qurl_for_gui_manual,
    weak_partial,
)
from pydidas.gui import utils
from pydidas.gui.gui_excepthook_ import gui_excepthook
from pydidas.resources import icons
from pydidas.version import VERSION
from pydidas.widgets import PydidasFileDialog, get_pyqt_icon_from_str
from pydidas.widgets.base_reimplementations import (
    PydidasFrameStack,
    PydidasStatusWidget,
)
from pydidas.widgets.dialogs import AcknowledgeBox, QuestionBox, WarningBox
from pydidas.widgets.windows import (
    AboutWindow,
    ExportEigerPixelmaskWindow,
    FeedbackWindow,
    GlobalSettingsWindow,
    ImageSeriesOperationsWindow,
    MaskEditorWindow,
    QtPathsWindow,
    UserConfigWindow,
)
from pydidas.workflow import WorkflowTree
from pydidas_qtcore import PydidasQApplication


TREE = WorkflowTree()


class MainMenu(QtWidgets.QMainWindow, PydidasQsettingsMixin):
    """
    Inherits from :py:class:`qtpy.QtWidgets.QMainWindow`.

    The MainWindowWindow is a bare QMainWindow with a menu.

    Parameters
    ----------
    parent : QtWidgets.QWidget, optional
        The widget's parent. The default is None.
    geometry : QtCore.QRect or list or tuple, optional
        The geometry as a 4-tuple or list. The entries are the top left
        corner coordinates (x0, y0) and width and height. If None, the
        default values will be used. The default is None.
    export_exit_state : bool, optional
        Flag to export the GUI state on exit. If True, the state will be
        exported to a file. The default is True.
    """

    STATE_FILENAME = f"pydidas_gui_state_{VERSION}.yaml"
    EXIT_STATE_FILENAME = f"pydidas_gui_exit_state_{VERSION}.yaml"
    MAIN_MENU_MENU_ACTIONS = MAIN_MENU_MENU_ACTIONS

    sig_close_main_window = QtCore.Signal()

    def __init__(
        self,
        parent: QtWidgets.QWidget | None = None,
        geometry: QtCore.QRect | list | tuple | None = None,
        export_exit_state: bool = True,
    ) -> None:
        QtWidgets.QMainWindow.__init__(self, parent)  # type: ignore[type]
        PydidasQsettingsMixin.__init__(self)
        sys.excepthook = gui_excepthook

        self._qtapp = PydidasQApplication.instance()
        self._qtapp.setWindowIcon(icons.pydidas_icon_with_bg())
        self._frame_stack: PydidasFrameStack = PydidasFrameStack()
        self._child_windows = {}
        self._actions = {}
        self._menus = {}
        self.__window_counter = 0
        self.__export_exit_state = export_exit_state

        self._setup_main_window_widget(geometry)
        self._create_logging_info_widget()
        self._add_config_windows()
        self._io_dialog = PydidasFileDialog()
        self._create_menu()

        self._help_shortcut = QtWidgets.QShortcut(QtCore.Qt.Key_F1, self)
        self._help_shortcut.activated.connect(self._open_help)
        self.setAttribute(QtCore.Qt.WA_DeleteOnClose)
        self._qtapp.aboutToQuit.connect(self._frame_stack.reset)
        self.sig_close_main_window.connect(self._qtapp.send_gui_close_signal)

    def _create_logging_info_widget(self) -> None:
        """Create the PydidasStatusWidget for logging and status messages."""
        self._info_widget = PydidasStatusWidget()
        self.addDockWidget(
            QtCore.Qt.BottomDockWidgetArea,
            self._info_widget,  # type: ignore[arg-type]
        )
        self._qtapp.sig_new_font_metrics.connect(self._resize_default_dock_area)
        self._resize_default_dock_area(*self._qtapp.font_metrics)
        self._info_widget.visibilityChanged.connect(self._update_info_widget_action)

    @QtCore.Slot(float, float)
    def _resize_default_dock_area(self, _width: float, height: float) -> None:
        """
        Resize the info widget based on the font metrics.

        Parameters
        ----------
        _width : float
            The new width.
        height : float
            The new height.
        """
        self.resizeDocks(
            [self._info_widget],  # type: ignore[arg-type]
            [int(5 * height)],
            QtCore.Qt.Vertical,
        )

    def _setup_main_window_widget(
        self, geometry: QtCore.QRect | list | tuple | None
    ) -> None:
        """
        Set up the main widget.

        Parameters
        ----------
        geometry : QtCore.QRect or tuple or list or None, optional
            The geometry as a 4-tuple or list. The entries are the top left
            corner coordinates (x0, y0) and width and height. If None, the
            default values will be used. The default is None.
        """
        if isinstance(geometry, (tuple, list)) and len(geometry) == 4:
            self.setGeometry(*geometry)
        elif isinstance(geometry, QtCore.QRect):
            self.setGeometry(geometry)
        else:
            self.setGeometry(40, 60, 1400, 1000)
        self.setCentralWidget(self._frame_stack)
        self.statusBar().showMessage("pydidas started")
        self.setWindowTitle("pydidas GUI")
        self.setWindowIcon(icons.pydidas_icon_with_bg())
        self.setFocus(QtCore.Qt.OtherFocusReason)

    def _add_config_windows(self) -> None:
        """Add the required widgets and signals for the global configuration window."""
        _frame = GlobalSettingsWindow()
        _frame.frame_activated(_frame.frame_index)
        self._child_windows["global_settings"] = _frame
        _frame = UserConfigWindow()
        _frame.frame_activated(_frame.frame_index)
        self._child_windows["user_config"] = _frame

    def _create_menu(self) -> None:
        """Create the application's main menu."""
        self._create_menu_actions()
        self._connect_menu_actions()
        self._add_actions_to_menu()

    def _create_menu_actions(self) -> None:
        """
        Create all required actions for the menu entries and store them.

        Actions are stored in the internal self._actions dictionary.
        """
        for _ref, _action_config in self.MAIN_MENU_MENU_ACTIONS.items():
            _icon_name = _action_config.get("icon", None)
            if _icon_name is not None:
                _icon = get_pyqt_icon_from_str(_icon_name)
                _action = QtWidgets.QAction(_icon, _action_config["label"], self)
            else:
                _action = QtWidgets.QAction(_action_config["label"], self)
            if _action_config.get("status_tip", None) is not None:
                _action.setStatusTip(_action_config["status_tip"])
            self._actions[_ref] = _action

    def _connect_menu_actions(self) -> None:
        """Connect all menu actions to their respective slots."""
        self._actions["store_state"].triggered.connect(self._action_store_state)
        self._actions["export_state"].triggered.connect(self._action_export_state)
        self._actions["restore_state"].triggered.connect(self._action_restore_state)
        self._actions["restore_exit_state"].triggered.connect(self._action_restore_exit)
        self._actions["import_state"].triggered.connect(self._action_import_state)
        self._actions["exit"].triggered.connect(self.close)
        self._actions["toggle_logging_dockable"].triggered.connect(
            self._action_toggle_info_widget
        )
        self._actions["open_settings"].triggered.connect(
            weak_partial(self.show_window, "global_settings")
        )
        self._actions["open_user_config"].triggered.connect(
            weak_partial(self.show_window, "user_config")
        )
        self._actions["tools_export_eiger_pixel_mask"].triggered.connect(
            weak_partial(self.create_and_show_temp_window, ExportEigerPixelmaskWindow)
        )
        self._actions["tools_image_series_ops"].triggered.connect(
            weak_partial(self.create_and_show_temp_window, ImageSeriesOperationsWindow)
        )
        self._actions["tools_clear_local_logs"].triggered.connect(
            utils.clear_local_log_files
        )
        self._actions["tools_mask_editor"].triggered.connect(
            weak_partial(self.create_and_show_temp_window, MaskEditorWindow)
        )
        self._actions["open_documentation_browser"].triggered.connect(
            utils.open_doc_in_browser
        )
        self._actions["open_about"].triggered.connect(
            weak_partial(self.create_and_show_temp_window, AboutWindow)
        )
        self._actions["open_paths"].triggered.connect(
            weak_partial(self.create_and_show_temp_window, QtPathsWindow)
        )
        self._actions["check_for_update"].triggered.connect(
            weak_partial(self.check_for_updates, force_check=True)
        )
        self._actions["open_feedback"].triggered.connect(
            weak_partial(self.create_and_show_temp_window, FeedbackWindow)
        )

    def _add_actions_to_menu(self) -> None:
        """Add the defined actions to the menu bar."""
        _menu = self.menuBar()

        _state_menu = QtWidgets.QMenu("&GUI state", self)
        _state_menu.addAction(self._actions["store_state"])
        _state_menu.addAction(self._actions["export_state"])
        _state_menu.addSeparator()
        _state_menu.addAction(self._actions["restore_state"])
        _state_menu.addAction(self._actions["restore_exit_state"])
        _state_menu.addAction(self._actions["import_state"])

        _file_menu = _menu.addMenu("&File")
        _file_menu.addMenu(_state_menu)
        _file_menu.addAction(self._actions["exit"])
        _menu.addMenu(_file_menu)

        _utilities_menu = _menu.addMenu("&Tools")
        _utilities_menu.addAction(self._actions["tools_export_eiger_pixel_mask"])
        _utilities_menu.addAction(self._actions["tools_image_series_ops"])
        _utilities_menu.addAction(self._actions["tools_mask_editor"])
        _utilities_menu.addSeparator()
        _utilities_menu.addAction(self._actions["tools_clear_local_logs"])
        _menu.addMenu(_utilities_menu)

        _options_menu = _menu.addMenu("&Options")
        _options_menu.addAction(self._actions["open_user_config"])
        _options_menu.addAction(self._actions["open_settings"])

        _window_menu = _menu.addMenu("&Window")
        _window_menu.addAction(self._actions["toggle_logging_dockable"])

        _help_menu = _menu.addMenu("&Help")
        _help_menu.addAction(self._actions["open_documentation_browser"])
        _help_menu.addSeparator()
        _help_menu.addAction(self._actions["open_feedback"])
        _help_menu.addAction(self._actions["open_paths"])
        _help_menu.addSeparator()
        _help_menu.addAction(self._actions["check_for_update"])
        _help_menu.addAction(self._actions["open_about"])
        _menu.addMenu(_help_menu)

        self._menus["file"] = _file_menu
        self._menus["state"] = _state_menu
        self._menus["utilities"] = _utilities_menu
        self._menus["options"] = _options_menu
        self._menus["window"] = _window_menu
        self._menus["help"] = _help_menu

    @QtCore.Slot()
    def _action_store_state(self) -> None:
        """Store the current GUI state in a generic file."""
        _reply = QuestionBox(
            "Store GUI state",
            "Do you want to store the current GUI state "
            "(and overwrite any previous states)?",
        ).exec_()
        if _reply:
            self.export_gui_state(
                PYDIDAS_STANDARD_CONFIG_PATH.joinpath(self.STATE_FILENAME)
            )

    @QtCore.Slot()
    def _action_export_state(self) -> None:
        """Store the current GUI state in a user-defined file."""
        _fname = self._io_dialog.get_saving_filename(
            caption="Export GUI state file",
            formats="All supported files (*.yaml *.yml);;YAML (*.yaml *.yml)",
            default_suffix=".yaml",
            qsettings_ref="MainWindowGuiState__export",
        )
        if _fname is not None:
            self.export_gui_state(_fname)

    @QtCore.Slot()
    def _action_restore_state(self) -> None:
        """Restore the GUI state from a generic file."""
        _reply = QuestionBox(
            "Restore GUI state",
            "Do you want to restore the GUI state? This will reset any changes"
            " you made and you might lose work.",
        ).exec_()
        if _reply:
            self.restore_gui_state(state="saved")

    @QtCore.Slot()
    def _action_restore_exit(self) -> None:
        """Restore the GUI to its state at the last exit."""
        _reply = QuestionBox(
            "Restore GUI state",
            "Do you want to restore the GUI state? This will reset any changes"
            " you made and you might lose work.",
        ).exec_()
        if _reply:
            self.restore_gui_state(state="exit")

    @QtCore.Slot()
    def _action_import_state(self) -> None:
        """Restore the GUI state from a user-defined file."""
        _fname = self._io_dialog.get_existing_filename(
            caption="Import GUI state file",
            formats="All supported files (*.yaml *.yml);;YAML (*.yaml *.yml)",
            qsettings_ref="MainWindowGuiState__import",
        )
        if _fname is not None:
            self.restore_gui_state(state="manual", filename=_fname)

    @QtCore.Slot()
    def _action_toggle_info_widget(self) -> None:
        """Toggle the visibility of the info widget."""
        _should_be_visible = not self._info_widget.isVisible()
        self._info_widget.setVisible(_should_be_visible)
        self._update_info_widget_action(_should_be_visible)

    @QtCore.Slot(bool)
    def _update_info_widget_action(self, visible: bool) -> None:
        """
        Update the action for toggling the info widget.

        Parameters
        ----------
        visible : bool
            The visibility state of the info widget.
        """
        _key = "Hide" if visible else "Show"
        _icon = "mdi::eye-remove-outline" if visible else "mdi::eye-plus-outline"
        self._actions["toggle_logging_dockable"].setText(f"{_key} logging widget")
        self._actions["toggle_logging_dockable"].setStatusTip(
            f"{_key} the 'logging and information' status widget."
        )
        self._actions["toggle_logging_dockable"].setIcon(get_pyqt_icon_from_str(_icon))

    def check_for_python_311(self) -> None:
        """Check if the current Python version is 3.11 and show a warning if so."""
        if sys.version_info[:2] == (3, 11):
            _msg = (
                "You are using Python 3.11, which nears its end of life. "
                "Pydidas will drop support for Python 3.11 in the near future "
                "(no later than summer 2027, possibly sooner)."
                "\n\nPlease update to a newer version of Python (3.12 to 3.14) "
                "as soon as possible to ensure continued support and compatibility."
            )
            _ack = WarningBox(
                "Support for Python 3.11 will be dropped", _msg
            )
    @QtCore.Slot()
    def check_for_updates(
        self, force_check: bool = False, auto_check: bool = False
    ) -> None:
        """
        Check if the pydidas version is up-to-date and show a dialog if not.

        Parameters
        ----------
        force_check : bool
            Flag to force a check even when the user disabled checking for
            updates. The default is False.
        auto_check : bool
            Flag to signalize an automatic update check. This will only display
            a notice when the local and remote versions differ. The default is False.
        """
        if (
            not self.q_settings_get("user/check_for_updates", default=True)
            and not force_check
        ):
            return
        _remote_v = utils.get_latest_release_tag()
        _ack_version = self.q_settings_get(
            "user/update_version_acknowledged", default=""
        )
        _text = utils.get_update_check_text(_remote_v, _ack_version)
        if auto_check and (_remote_v <= VERSION or _remote_v in ["-1", _ack_version]):
            return
        _ack = AcknowledgeBox(
            show_checkbox=auto_check,
            text=_text,
            text_preformatted=True,
            title=(
                "Pydidas update available"
                if _remote_v > VERSION
                else "Pydidas version information"
            ),
        ).exec_()
        if _ack:
            self.q_settings_set("user/update_version_acknowledged", _remote_v)

    @QtCore.Slot(str)
    def update_status(self, text: str) -> None:
        """
        Get a text message and show it in the global status widget.

        This slot can be used by any QObject to send an update which will be
        added to the global list of status messages.

        Parameters
        ----------
        text : str
            The status message.
        """
        self.statusBar().showMessage(text)
        self._info_widget.add_status(text)

    @QtCore.Slot(str)
    def show_window(self, name: str) -> None:
        """
        Show a separate window.

        Parameters
        ----------
        name : str
            The name key of the window to be shown.
        """
        _index = self._child_windows[name].frame_index
        self._child_windows[name].frame_activated(_index)
        self._child_windows[name].show()
        self._child_windows[name].raise_()

    @QtCore.Slot(object)
    def create_and_show_temp_window(self, window: QtWidgets.QWidget) -> None:
        """
        Show the given temporary window.

        Parameters
        ----------
        window : type[QtWidgets.QWidget]
            The window class to be instantiated and shown.
        """
        _name = f"temp_window_{self.__window_counter:03d}"
        self.__window_counter += 1
        self._child_windows[_name] = window()  # type: ignore[operator]
        self._child_windows[_name].sig_closed.connect(
            weak_partial(self.remove_window_from_children, _name)
        )
        self._child_windows[_name].show()

    @QtCore.Slot(str)
    def remove_window_from_children(self, name: str) -> None:
        """
        Remove the specified window from the list of child window.

        Parameters
        ----------
        name : str
            The name key for the window.
        """
        if name in self._child_windows:
            del self._child_windows[name]

    def export_gui_state(self, filename: Path | str) -> None:
        """
        This function exports the GUI state.

        Parameters
        ----------
        filename : Path or str
            The full file system path of the configuration file.
        """
        if isinstance(filename, str):
            filename = Path(filename)
        if not filename.parent.is_dir():
            filename.parent.mkdir(parents=True)
        _state = self.__get_window_states()
        for _index, _frame in enumerate(self._frame_stack.current_frames):
            _entry, _frame_state = _frame.export_state()
            _state[f"frame::{_entry}"] = _frame_state
        for _key, _context in GLOBAL_CONTEXTS.items():
            _state[f"context::{_key}"] = _context.get_param_values_as_dict(
                filter_types_for_export=True
            )
        _state["context::workflow_tree"] = TREE.export_to_string()
        _state["pydidas_version"] = VERSION
        with open(filename, "wt", encoding="UTF-8") as _file:
            yaml.dump(_state, _file, Dumper=yaml.SafeDumper)

    def __get_window_states(self) -> dict:
        """
        Get the states of the main window and all child windows for exporting.

        Returns
        -------
        _window_states : dict
            The dictionary with the required information to store and restore
            window states.
        """
        _window_states = {}
        for _key, _window in self._child_windows.items():
            if not _key.startswith("temp_window"):
                _window_states[f"window::{_key}"] = _window.export_window_state()
        _window_states["main"] = self.export_main_window_state()
        return _window_states

    def export_main_window_state(self) -> dict:
        """
        Export the main window's state.

        Returns
        -------
        dict
            The state of the main window required to restore the look.
        """
        _relative_geometry = list(self.geometry().getRect())  # type: ignore[attr-defined]
        _relative_geometry[0] -= self.screen().geometry().x()
        _relative_geometry[1] -= self.screen().geometry().y()
        _state = {
            "geometry": tuple(_relative_geometry),
            "maximized": self.isMaximized(),
            "screen": self._qtapp.screens().index(
                self.window().windowHandle().screen()
            ),
            "frame_index": self._frame_stack.currentIndex(),
        }
        return _state

    def restore_gui_state(
        self, state: str = "saved", filename: str | Path | None = None
    ) -> None:
        """
        Restore the window states from saved information.

        If the filename is not specified, the internally used file for storing
        the state will be opened.

        Parameters
        ----------
        state: str
            The state to be restored. Can be "saved" to restore the last
            saved state, "exit" to restore the state on exit or "manual" to
            manually give a filename. The default is "saved".
        filename : str or Path or None, optional
            The filename to be used to restore the state. This kwarg will
            only be used if the state kwarg is set to "manual".
        """
        _resolved_filename: Path | None = self._resolve_state_filename(state, filename)
        if _resolved_filename is None or not os.path.isfile(_resolved_filename):
            return
        with open(_resolved_filename, "rt", encoding="UTF-8") as _file:
            _state = yaml.load(_file, Loader=yaml.SafeLoader)
        if _state is None:
            return
        _errors = ""
        restore_functions = [
            lambda: utils.restore_global_objects(_state),
            lambda: self.restore_frame_states(_state),
            lambda: self.restore_window_states(_state),
            lambda: self.restore_main_window_state(_state.get("main", {})),
        ]
        for _func in restore_functions:
            try:
                _func()
            except UserConfigError as exc:
                _errors += f"{exc!s}\n"
        if _errors:
            raise UserConfigError(_errors)

    def _resolve_state_filename(
        self, state: str, filename: str | Path | None
    ) -> Path | None:
        """
        Get the correct filename based on the requested state.

        Parameters
        ----------
        state : str
            The state to be restored. Can be "saved" to restore the last
            saved state, "exit" to restore the state on exit or "manual" to
            manually give a filename.
        filename : str or Path or None
            The filename to be used to restore the state. This kwarg will
            only be used if the state kwarg is set to "manual".
        """
        state_upper = state.upper()

        if state_upper == "NONE":
            return None
        if state_upper == "SAVED":
            return utils.get_standard_state_full_filename(self.STATE_FILENAME)
        if state_upper == "EXIT":
            _path = utils.get_standard_state_full_filename(self.EXIT_STATE_FILENAME)
            if _path and not _path.is_file():
                _exit_states = utils.get_available_exit_states(self.EXIT_STATE_FILENAME)
                if not _exit_states:
                    return None
                _path = utils.get_standard_state_full_filename(_exit_states[-1])
            return _path if _path else None
        if state_upper == "MANUAL":
            if filename is None:
                raise UserConfigError(
                    "A filename must be supplied for 'manual' gui state restoration."
                )
            _path = Path(filename)
            if _path.is_file():
                return _path
        raise UserConfigError(f"The given state '{state}' cannot be interpreted.")

    def restore_window_states(self, state: dict) -> None:
        """
        Get the states of the main's child windows for exporting.

        Returns
        -------
        state : dict
            The dictionary with the required information to store and restore
            window states.
        """
        _errors = ""
        for _key, _window in self._child_windows.items():
            try:
                _window.restore_window_state(state[f"window::{_key}"])
            except Exception as exc:  # noqa BLE001
                _errors += f"Window '{_key}':\n{exc!s}\n"
        if _errors:
            raise UserConfigError(f"--- Window states ---\n{_errors}")

    def restore_main_window_state(self, state: dict) -> None:
        """
        Restore the main window's state from saved information.

        Parameters
        ----------
        state : dict
            The stored state of the main window.
        """
        try:
            if self._qtapp.screen_to_use is not None:
                state["screen"] = self._qtapp.screen_to_use
            _screens = self._qtapp.screens()
            _screen_no = state.get("screen", 0)
            _target_screen = _screens[_screen_no if _screen_no < len(_screens) else 0]
            _target_screen_geo = _target_screen.availableGeometry()
            if state["geometry"][0] + state["geometry"][2] > _target_screen_geo.width():
                state["geometry"][2] = _target_screen_geo.width() - state["geometry"][0]
            if (
                state["geometry"][1] + state["geometry"][3]
                > _target_screen_geo.height()
            ):
                state["geometry"][3] = (
                    _target_screen_geo.height() - state["geometry"][1]
                )
            state["geometry"][0] += _target_screen_geo.x()
            state["geometry"][1] += _target_screen_geo.y()
            if state["maximized"] and PydidasQApplication.platformName() != "xcb":
                self.setWindowState(QtCore.Qt.WindowMaximized)
            _frame_index = state["frame_index"]
            if _frame_index >= 0:
                self._frame_stack.setCurrentIndex(_frame_index)
            self.setGeometry(*state["geometry"])
        except Exception as exc:  # noqa BLE001
            raise UserConfigError(f"--- Main window state ---\n{exc!s}\n")

    def restore_frame_states(self, state: dict) -> None:
        """
        Restore the states of all the frames in the PydidasFrameStack.

        Parameters
        ----------
        state : dict
            The state information for all frames.
        """
        _frame_states = {
            _key.removeprefix("frame::"): _val
            for _key, _val in state.items()
            if _key.startswith("frame::")
        }
        self._frame_stack.restore_frame_state_info(_frame_states)

    @QtCore.Slot()
    def _open_help(self) -> None:
        """
        Open the help in a browser.

        This slot will check whether a help file exists for the current
        frame and open the respective help file if it exits or the main
        documentation if it does not.
        """
        _frame_class = self._frame_stack.currentWidget().__class__.__name__
        _doc_file = doc_path_for_gui_manual(_frame_class, "frame")

        if os.path.exists(_doc_file):
            _url = doc_qurl_for_gui_manual(_frame_class, "frame")
        else:
            _url = DOC_HOME_QURL
        _ = QtGui.QDesktopServices.openUrl(_url)

    def deleteLater(self) -> None:
        """
        Add deleteLater entries for the associated windows.
        """
        for _window in self._child_windows.values():
            try:
                _window.deleteLater()
            except RuntimeError:
                pass
        super().deleteLater()

    def closeEvent(self, event: QtCore.QEvent) -> None:
        """
        Handle the Qt closeEvent.

        This method adds calls to the child windows to close themselves.

        Parameters
        ----------
        event : QtCore.QEvent
            The closing event.
        """
        _reply = QuestionBox(
            "Exit confirmation", "Do you want to close the pydidas window?"
        ).exec_()
        if not _reply:
            event.ignore()
            return
        if self.__export_exit_state:
            self.export_gui_state(
                PYDIDAS_STANDARD_CONFIG_PATH.joinpath(self.EXIT_STATE_FILENAME)
            )
        self.sig_close_main_window.emit()
        event.accept()
