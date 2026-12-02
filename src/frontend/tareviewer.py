from PySide6.QtWidgets import QApplication, QDialog, QVBoxLayout, QMessageBox
from PySide6.QtCore import Qt, QEvent
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import math

from frontend.ui.uitare_viewer import Ui_TareViewerDialog

class TareViewerDialog(QDialog):
    r"""
    Dialog for visualizing tare readings of a selected sensor.
    """
    def __init__(self, serial_number, folder_content, parent=None):
        r"""
        Initialize the dialog and connect signals.
        \param serial_number (str): Sensor serial number.
        \param folder_content (FolderContent): Backend accessor for tare files.
        \param parent (QWidget, optional): Parent widget.
        """
        super().__init__(parent)
        self.ui = Ui_TareViewerDialog()
        self.ui.setupUi(self)
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowMinMaxButtonsHint)

        self.serial_number = serial_number

        self.folder_content = folder_content
        self.tares_data = []
        self.ax = None
        self.annot = None
        self.max_points = 2000
        self.zoom_fraction = 1.0
        self.pan_fraction = 0.0
        self.x_min = None
        self.x_max = None
        self.selected_parent_dirs = None

        self.setWindowTitle(self.tr("Tare Viewer - {serial_number}").format(serial_number=self.serial_number))

        self.figure = Figure()
        self.canvas = FigureCanvas(self.figure)

        layout = QVBoxLayout()
        layout.addWidget(self.canvas)
        self.ui.plotContainer.setLayout(layout)

        self.ui.comboBox.setEditable(True)
        self.ui.comboBox.lineEdit().setReadOnly(True)
        self.ui.comboBox.installEventFilter(self)
        self.ui.comboBox.lineEdit().installEventFilter(self)
        self.ui.comboBox.view().viewport().installEventFilter(self)
        self.canvas.mpl_connect("motion_notify_event", self.on_mouse_move)
        self.canvas.mpl_connect("scroll_event", self.on_wheel_zoom)
        self.ui.plotScrollBar.setRange(0, 0)
        self.ui.plotScrollBar.setPageStep(1000)
        self.ui.plotScrollBar.setSingleStep(20)
        self.ui.plotScrollBar.setValue(0)
        self.ui.plotScrollBar.setToolTip(self.tr("Horizontal position"))
        self.ui.plotScrollBar.valueChanged.connect(self.on_scroll_pan)

        self.load_data()

    def load_data(self):
        r"""
        Load all tare files for the sensor and populate the range selector.
        """
        self.tares_data = self.folder_content.read_tares(self.serial_number)

        if not self.tares_data:
            self.figure.clear()
            ax = self.figure.add_subplot(111)
            ax.set_title(self.tr("No tare data"))
            ax.grid(True)
            self.canvas.draw()
            QMessageBox.information(self, self.tr("Tare Viewer"), self.tr("No tare files found for this sensor."))
            return

        parent_dirs = sorted({t.get("parent_dir") for t in self.tares_data if t.get("parent_dir")})
        self.ui.comboBox.blockSignals(True)
        self.ui.comboBox.clear()
        self.ui.comboBox.addItem(self.tr("All Data"), None)
        for d in parent_dirs:
            self.ui.comboBox.addItem(d, d)
        for i in range(self.ui.comboBox.count()):
            item = self.ui.comboBox.model().item(i)
            item.setCheckable(True)
            item.setCheckState(Qt.CheckState.Checked)
        self.ui.comboBox.blockSignals(False)

        self.update_range()

    def update_plot(self):
        r"""
        Draw tare curves according to current directory filter and view window.
        Applies basic downsampling for performance.
        """
        self.figure.clear()
        self.ax = self.figure.add_subplot(111)
        ax = self.ax
        self.figure.subplots_adjust(left=0.18, bottom=0.18)
        ax.grid(True)
        ax.set_xlabel(self.tr("Location (m)"), fontsize=9)
        ax.set_ylabel(self.tr("Tare Value"), fontsize=9)

        eff_max_points = min(10000, max(1, int(self.max_points / max(0.05, self.zoom_fraction))))

        self.line_original_data = {}
        self.line_meta = {}
        has_plot = False
        tares_to_plot = [
            tare for tare in self.tares_data
            if tare and "data" in tare and (self.selected_parent_dirs is None or tare.get("parent_dir") in self.selected_parent_dirs)
        ]
        for tare in tares_to_plot:
            data = tare["data"]
            label = tare["timestamp"]
            parent_dir = tare.get("parent_dir") or ""
            factor = self._extract_mm_factor(parent_dir)  # meters per index

            try:
                if isinstance(data, list):
                    if data and isinstance(data[0], (list, tuple)) and len(data[0]) == 2:
                        y_full = [pt[1] for pt in data]
                        n = len(y_full)
                        indices = list(range(n))
                        if n > eff_max_points:
                            step = math.ceil(n / eff_max_points)
                            indices = list(range(0, n, step))
                        x = [i * factor for i in indices]
                        y = [y_full[i] for i in indices]
                        line, = ax.plot(x, y, label=label)
                        self.line_original_data[line] = y_full
                        self.line_meta[line] = {"factor": factor, "n": n}
                        has_plot = True
                    elif data and isinstance(data[0], (int, float)):
                        y_full = data
                        n = len(y_full)
                        indices = list(range(n))
                        if n > eff_max_points:
                            step = math.ceil(n / eff_max_points)
                            indices = list(range(0, n, step))
                        x = [i * factor for i in indices]
                        y = [y_full[i] for i in indices]
                        line, = ax.plot(x, y, label=label)
                        self.line_original_data[line] = y_full
                        self.line_meta[line] = {"factor": factor, "n": n}
                        has_plot = True
                elif isinstance(data, dict):
                    if "x" in data and "y" in data:
                        y_full = data["y"]
                        n = len(y_full)
                        indices = list(range(n))
                        if n > eff_max_points:
                            step = math.ceil(n / eff_max_points)
                            indices = list(range(0, n, step))
                        x = [i * factor for i in indices]
                        y = [y_full[i] for i in indices]
                        line, = ax.plot(x, y, label=label)
                        self.line_original_data[line] = y_full
                        self.line_meta[line] = {"factor": factor, "n": n}
                        has_plot = True
            except Exception as e:
                print(f"Error plotting tare {tare.get('filename')}: {e}")

        if has_plot:
            all_x = []
            for line in ax.lines:
                xdata = line.get_xdata()
                if xdata is not None and len(xdata) > 0:
                    all_x.extend(xdata)
            if all_x:
                self.x_min = min(all_x)
                self.x_max = max(all_x)
            else:
                self.x_min = None
                self.x_max = None
            parent_dirs = {t.get("parent_dir") for t in tares_to_plot if t.get("parent_dir")}
            title_text = ", ".join(sorted(parent_dirs)) if parent_dirs else self.serial_number
            self.apply_view()
            self._sync_scrollbar()
            ax.legend()
            ax.set_title(title_text)
            self.init_annotation()
        else:
            self.x_min = None
            self.x_max = None
            ax.set_title("" if not tares_to_plot else self.tr("No Valid Data"))
            self.annot = None

        self.canvas.draw()

    def eventFilter(self, obj, event):
        r"""
        Intercept combobox events to toggle multi-select items without closing the popup.
        """
        t = event.type()
        if obj is self.ui.comboBox.view().viewport() and t == QEvent.Type.MouseButtonRelease:
            index = self.ui.comboBox.view().indexAt(event.position().toPoint())
            if index.isValid():
                self._toggle_range_item(index.row())
                return True
        elif obj is self.ui.comboBox.lineEdit() and t == QEvent.Type.MouseButtonPress:
            self.ui.comboBox.showPopup()
            return True
        elif obj is self.ui.comboBox and t == QEvent.Type.Wheel:
            return True
        return super().eventFilter(obj, event)

    def _toggle_range_item(self, row):
        r"""
        Toggle a tare directory item or toggle all items when row 0 ('All Data') is clicked.
        """
        model = self.ui.comboBox.model()
        if row == 0:
            state = Qt.CheckState.Unchecked if model.item(0).checkState() == Qt.CheckState.Checked else Qt.CheckState.Checked
            for i in range(model.rowCount()):
                model.item(i).setCheckState(state)
        else:
            item = model.item(row)
            item.setCheckState(Qt.CheckState.Unchecked if item.checkState() == Qt.CheckState.Checked else Qt.CheckState.Checked)
            all_on = all(model.item(i).checkState() == Qt.CheckState.Checked for i in range(1, model.rowCount()))
            model.item(0).setCheckState(Qt.CheckState.Checked if all_on else Qt.CheckState.Unchecked)
        self.update_range()

    def update_range(self):
        r"""
        Handle changes of the Display Range combobox (tare directory filter).
        """
        model = self.ui.comboBox.model()
        all_on = model.item(0).checkState() == Qt.CheckState.Checked
        checked = [
            model.item(i).data(Qt.ItemDataRole.UserRole)
            for i in range(1, model.rowCount())
            if model.item(i).checkState() == Qt.CheckState.Checked
        ]
        self.selected_parent_dirs = None if all_on else set(checked)
        self.ui.comboBox.lineEdit().setText(self.tr("All Data") if all_on else ", ".join(checked))
        self.update_plot()

    def apply_view(self):
        r"""
        Apply horizontal zoom and pan to the current axes.
        """
        if self.ax is None or self.x_min is None or self.x_max is None:
            return
        total = self.x_max - self.x_min
        if total <= 0:
            return
        window = total * self.zoom_fraction
        window = max(window, total * 0.002)
        max_pan = max(0.0, total - window)
        offset = self.pan_fraction * max_pan
        left = self.x_min + offset
        right = left + window
        self.ax.set_xlim(left, right)

    def on_scroll_pan(self, value):
        r"""
        Scroll bar moved: update pan position along the x-axis.
        """
        maximum = self.ui.plotScrollBar.maximum()
        self.pan_fraction = value / maximum if maximum > 0 else 0.0
        self.apply_view()
        self.canvas.draw_idle()

    def on_wheel_zoom(self, event):
        r"""
        Ctrl + mouse wheel zooms around the cursor; mouse wheel alone pans.
        """
        if self.ax is None or self.x_min is None or self.x_max is None:
            return
        if event.inaxes != self.ax or event.xdata is None:
            return

        modifiers = QApplication.keyboardModifiers()
        gui_event = getattr(event, "guiEvent", None)
        if gui_event is not None:
            modifiers |= gui_event.modifiers()
        control_pressed = (
            event.key in ("control", "ctrl")
            or bool(modifiers & Qt.KeyboardModifier.ControlModifier)
        )
        if not control_pressed:
            step = max(1, self.ui.plotScrollBar.pageStep() // 10)
            direction = -1 if event.button == "up" else 1
            self.ui.plotScrollBar.setValue(self.ui.plotScrollBar.value() + direction * step)
            return

        if event.button == "up":
            factor = 0.7
        elif event.button == "down":
            factor = 1.35
        else:
            return

        total = self.x_max - self.x_min
        if total <= 0:
            return

        new_zoom = self.zoom_fraction * factor
        new_zoom = min(max(new_zoom, 0.002), 1.0)

        window = total * new_zoom
        if window >= total:
            self.zoom_fraction = 1.0
            self.pan_fraction = 0.0
        else:
            current_left, current_right = self.ax.get_xlim()
            current_window = current_right - current_left
            cursor_ratio = (event.xdata - current_left) / current_window if current_window > 0 else 0.5
            cursor_ratio = min(max(cursor_ratio, 0.0), 1.0)
            left = event.xdata - cursor_ratio * window
            left = max(self.x_min, min(left, self.x_max - window))
            max_pan = self.x_max - self.x_min - window
            self.zoom_fraction = new_zoom
            self.pan_fraction = (left - self.x_min) / max_pan if max_pan > 0 else 0.0

        self._sync_scrollbar()

        self.apply_view()
        self.canvas.draw_idle()

    def _sync_scrollbar(self):
        r"""
        Synchronize the horizontal scrollbar range and position with current zoom and pan state.
        """
        scale = 1000
        page_step = max(1, round(scale * self.zoom_fraction))
        maximum = max(0, scale - page_step)
        self.ui.plotScrollBar.blockSignals(True)
        self.ui.plotScrollBar.setPageStep(page_step)
        self.ui.plotScrollBar.setRange(0, maximum)
        self.ui.plotScrollBar.setValue(round(self.pan_fraction * maximum))
        self.ui.plotScrollBar.blockSignals(False)

    def init_annotation(self):
        r"""
        Create an annotation object used for hover readouts.
        """
        if self.ax is None:
            return
        self.annot = self.ax.annotate(
            "",
            xy=(0, 0),
            xytext=(15, 15),
            textcoords="offset points",
            bbox=dict(boxstyle="round", fc="w"),
            arrowprops=dict(arrowstyle="->"),
        )
        self.annot.set_visible(False)

    def on_mouse_move(self, event):
        r"""
        Update the hover annotation with the nearest data point.
        """
        if self.ax is None or not self.ax.lines:
            return
        if event.inaxes != self.ax:
            if self.annot and self.annot.get_visible():
                self.annot.set_visible(False)
                self.canvas.draw_idle()
            return

        if event.xdata is None or event.ydata is None:
            return

        best_line = None
        best_idx = None
        best_dist = None

        for line in self.ax.lines:
            xdata = line.get_xdata()
            ydata = line.get_ydata()
            if xdata is None or len(xdata) == 0:
                continue
            closest_idx = min(range(len(xdata)), key=lambda i: abs(xdata[i] - event.xdata))
            dx = xdata[closest_idx] - event.xdata
            dy = ydata[closest_idx] - event.ydata
            dist = dx * dx + dy * dy
            if best_dist is None or dist < best_dist:
                best_dist = dist
                best_line = line
                best_idx = closest_idx

        if best_line is None or best_idx is None:
            return

        y_full = getattr(self, "line_original_data", {}).get(best_line)
        meta = getattr(self, "line_meta", {}).get(best_line, {})
        factor = meta.get("factor", 1.0)
        n = meta.get("n", len(y_full) if y_full is not None else 0)
        if y_full and n > 0 and factor > 0:
            idx_full = int(round(event.xdata / factor))
            idx_full = max(0, min(n - 1, idx_full))
            x = idx_full * factor
            y = y_full[idx_full]
        else:
            xdata = best_line.get_xdata()
            ydata = best_line.get_ydata()
            x = xdata[best_idx]
            y = ydata[best_idx]

        if self.annot is None:
            self.init_annotation()
            if self.annot is None:
                return

        self.annot.xy = (x, y)
        self.annot.set_text(self.tr("Location: {x:.4f}\nValue: {y:.2f}").format(x=x, y=y))
        self.annot.set_visible(True)
        self.canvas.draw_idle()

    def _extract_mm_factor(self, parent_dir):
        r"""
        Return meters-per-index based on directory name like 'tareDir_1_3_mm'.
        If parsing fails, default to 1.0.
        """
        try:
            token = parent_dir
            if "tareDir_" in token and token.endswith("_mm"):
                core = token[len("tareDir_") : -len("_mm")]
                parts = core.split("_")
                if len(parts) == 1:
                    mm = float(parts[0])
                else:
                    mm = float(parts[0] + "." + "".join(parts[1:]))
                return mm / 1000.0
        except Exception:
            pass
        return 1.0
