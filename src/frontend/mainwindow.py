
r"""
Defines the main Graphical User Interface.

\author Xiali Song, Bertram Richter
\date 2025
"""

import codecs
import logging
import shutil
import subprocess
import sys
import os
import json
import webbrowser
import zipfile

from PySide6.QtGui import QIcon, QColor, QBrush
from PySide6.QtSvgWidgets import QSvgWidget
from PySide6.QtWidgets import QApplication, QMainWindow, QMessageBox, QTableWidgetItem, QHeaderView, QDialog, \
	QFileDialog, QPushButton, QWidget, QHBoxLayout, QLabel, QVBoxLayout, QLineEdit, QComboBox, QDateEdit, \
	QProgressDialog, QInputDialog, QAbstractItemView, QAbstractItemDelegate
from PySide6.QtCore import QTranslator, Qt, QCoreApplication, QSize, QDate, QLibraryInfo

from frontend.columnconfigurator import ColumnConfigurator
from frontend.metadataeditor import MetadataEditor
from frontend.renamesensor import RenameSensor
from frontend.trashmanager import TrashManager
from frontend.ui.uimain import Ui_MainWindow
from backend.keyhandler import KeyHandler
from backend.foldercontent import FolderContent
from frontend.configmanager import ConfigManager
from frontend.hoverinfo import HoverInfo
from frontend.tableoperator import TableOperator
from frontend.keystatus import ActivationStatus
from frontend.ui.uiopen import Ui_Open
from frontend.searchandreplacedialog import SearchAndReplaceDialog
from frontend.tareviewer import TareViewerDialog
from utils.utils import format_json_to_html

logging.basicConfig(
	filename='fosKeyManOperation.log',
	level=logging.INFO,
	format='%(asctime)s - %(levelname)s - %(message)s',
	datefmt='%Y-%m-%d %H:%M:%S'
)


class MainWindow(QMainWindow):
	r"""
	Main User Interface for the application.

	This class represents the main window of the application, which includes setting up the UI, loading configurations,
	initializing handlers, setting up the table, and connecting various actions for user interaction.
	"""
	def __init__(self):
		super().__init__()

		self.ui = Ui_MainWindow()
		self.ui.setupUi(self)
		self.directory1 = None
		self.directory2 = None
		self.directory3 = None
		self.key_handler = None
		self.folder_content = None
		self.config_manager = ConfigManager(file_path('fosKeyManConfig.json'))
		self.directory1, self.directory2, self.directory3, self.language, self.custom_columns = self.config_manager.check_and_load_previous_config()
		self.translator = QTranslator(self)
		self.qt_translator = QTranslator(self)
		self.table_operator = TableOperator(self.ui.tableWidget)
		self.connect_actions()
		self.hover_info = HoverInfo(self.ui.tableWidget, self)
		self.ui.tableWidget.cellClicked.connect(self.table_cell_info)
		self.ui.searchPushButton.clicked.connect(self.execute_search)
		self.setWindowIcon(QIcon(resource_path('resources/foskeyman_logo_short.svg')))
		self.adjust_window_size()
		self.dynamic_filter_inputs = {}
		self._building_table = False
		self._bulk_edit_propagating = False
		self.ui.tableWidget.itemChanged.connect(self.handle_bulk_edit_item_changed)

	def adjust_window_size(self):
		r"""
		Dynamically adapts window size to available screen space.
		"""
		screen = self.screen()
		screen_size = screen.availableGeometry()

		width = int(screen_size.width() * 0.7)
		height = int(screen_size.height() * 0.6)

		self.resize(width, height)

	def show_and_check_config(self):
		r"""
		Show the main window and check the configuration. Switch the language based on the saved configuration.
		
		If all required paths (directory1, directory2) are valid, it will set up the table.
		If any of the paths are missing, it will open the setting dialog for the user to initialize the configuration.
		"""
		self.show()
		self.switch_language(self.language)
		if self.directory1 and self.directory2 and self.directory3:
			self.initialize_handlers()
			self.setup_table()
			self.setup_filter_dockwidget()
		else:
			self.open_setting_dialog()

	def setup_filter_dockwidget(self):
		r"""
		Dynamically set up the filter dock widget based on the current table columns.
		"""
		layout = self.ui.filterFormLayout

		while layout.rowCount():
			layout.removeRow(0)

		self.dynamic_filter_inputs = {}

		status_label = QLabel(self.tr("Status"), self)
		status_combo = QComboBox(self)
		status_combo.addItems([
			self.tr("All"),
			self.tr("Activated"),
			self.tr("Deactivated")
		])
		layout.addRow(status_label, status_combo)
		self.dynamic_filter_inputs["Status"] = status_combo

		serial_label = QLabel(self.tr("Serial Number"), self)
		serial_input = QLineEdit(self)
		layout.addRow(serial_label, serial_input)
		self.dynamic_filter_inputs["Serial Number"] = serial_input

		name_label = QLabel(self.tr("Sensor Name"), self)
		name_input = QLineEdit(self)
		layout.addRow(name_label, name_input)
		self.dynamic_filter_inputs["Sensor Name"] = name_input

		for col in self.custom_columns:
			label = QLabel(col, self)
			line_edit = QLineEdit(self)
			line_edit.setObjectName(f"{col}LineEdit")
			layout.addRow(label, line_edit)
			self.dynamic_filter_inputs[col] = line_edit

		date_container = QWidget(self)
		date_layout = QHBoxLayout(date_container)
		date_layout.setContentsMargins(0, 0, 0, 0)

		start_label = QLabel(self.tr("Start"), self)
		start_date_edit = QDateEdit(self)
		start_date_edit.setDisplayFormat("yyyy-MM-dd")
		start_date_edit.setCalendarPopup(True)
		start_date_edit.setDate(QDate(2000, 1, 1))
		start_date_edit.setProperty("filterActive", False)
		start_date_edit.setEnabled(False)

		end_label = QLabel(self.tr("End"), self)
		end_date_edit = QDateEdit(self)
		end_date_edit.setDisplayFormat("yyyy-MM-dd")
		end_date_edit.setCalendarPopup(True)
		end_date_edit.setDate(QDate.currentDate())
		end_date_edit.setProperty("filterActive", False)
		end_date_edit.setEnabled(False)

		date_toggle = QPushButton(self.tr("Off"), self)
		date_toggle.setCheckable(True)
		date_toggle.toggled.connect(start_date_edit.setEnabled)
		date_toggle.toggled.connect(end_date_edit.setEnabled)
		date_toggle.toggled.connect(
			lambda enabled: start_date_edit.setProperty("filterActive", enabled)
		)
		date_toggle.toggled.connect(
			lambda enabled: end_date_edit.setProperty("filterActive", enabled)
		)
		date_toggle.toggled.connect(
			lambda enabled: date_toggle.setText(self.tr("On") if enabled else self.tr("Off"))
		)

		date_layout.addWidget(start_label)
		date_layout.addWidget(start_date_edit)
		date_layout.addWidget(end_label)
		date_layout.addWidget(end_date_edit)

		layout.addRow(QLabel(self.tr("lastEditDate"), self), date_toggle)
		layout.addRow(date_container)
		self.dynamic_filter_inputs["start"] = start_date_edit
		self.dynamic_filter_inputs["end"] = end_date_edit
		self.dynamic_filter_inputs["date_toggle"] = date_toggle

	def connect_actions(self):
		r"""
		Connect UI actions to corresponding methods.
		"""
		# actions for switch language
		self.ui.actionEnglish.triggered.connect(lambda: self.switch_language('english'))
		self.ui.actionGerman.triggered.connect(lambda: self.switch_language('german'))
		# actions for table setup (connect directory)
		self.ui.actionOpen.triggered.connect(self.open_setting_dialog)
		# activate, deactivate, select all actions
		self.ui.actionActive.triggered.connect(self.toggle_activation)
		self.ui.actionDeactive.triggered.connect(self.toggle_deactivation)
		self.ui.actionSelectAll.triggered.connect(self.table_operator.check_all_boxes)
		# actions for right side tool widget
		self.ui.actionFilter.triggered.connect(self.open_filter_widget)
		self.ui.actionInformation.triggered.connect(self.open_info_widget)
		self.ui.filterDockWidget.visibilityChanged.connect(self.ui.actionFilter.setChecked)
		self.ui.infoDockWidget.visibilityChanged.connect(self.ui.actionInformation.setChecked)
		self.ui.actionSearch.triggered.connect(self.open_search_widget)
		self.ui.searchDockWidget.visibilityChanged.connect(self.ui.actionSearch.setChecked)
		# actions in filter tool widget
		self.ui.filterButton.clicked.connect(
			lambda: self.table_operator.filter_table(self.dynamic_filter_inputs)
		)
		self.ui.cancelButton.clicked.connect(
			lambda: self.table_operator.reset_filter(self.dynamic_filter_inputs)
		)
		self.ui.actionRefresh.triggered.connect(self.setup_table)
		self.ui.actionDelete.triggered.connect(self.delete_keyfile)
		self.ui.actionDeletedKeyfiles.triggered.connect(self.open_trash_manage_dialog)
		self.ui.actionRenameSensor.triggered.connect(self.rename_sensor_name)
		self.ui.actionExit.triggered.connect(self.exit_application)
		self.ui.actionDocumentation.triggered.connect(self.open_documentation)
		self.ui.actionImportKeyfiles.triggered.connect(self.keyfile_import)
		self.ui.actionExportKeyfiles.triggered.connect(self.keyfile_export)
		self.ui.actionAbout.triggered.connect(self.show_about_dialog)
		self.ui.actionSaveChange.triggered.connect(self.save_as_json)
		self.ui.actionEdit.triggered.connect(self.open_json_edit_dialog)
		self.ui.actionTableColumn.triggered.connect(self.open_column_configurator)

		self.ui.actionExport.triggered.connect(self.export_table_as_csv)
		# add search and replace
		self.ui.actionSearchandReplace.triggered.connect(self.open_search_replace_dialog)
		# add tare viewer
		self.ui.actionTareViewer.triggered.connect(self.open_tare_viewer)

	def open_tare_viewer(self):
		r"""
		Open the Tare Viewer dialog for the selected sensor.
		"""
		checked_serial_numbers = self.get_checked_serial_numbers()

		# If no checkbox selected, try to use the currently selected row
		if not checked_serial_numbers:
			selected_items = self.ui.tableWidget.selectedItems()
			if selected_items:
				row = selected_items[0].row()
				serial_number = self.ui.tableWidget.item(row, 2).data(Qt.ItemDataRole.UserRole + 2)
				checked_serial_numbers = [serial_number]

		if not checked_serial_numbers:
			QMessageBox.warning(self, self.tr("Error"), self.tr("Please select a sensor to view tares."))
			return

		if len(checked_serial_numbers) > 1:
			QMessageBox.warning(self, self.tr("Warning"), self.tr("Please select only one sensor at a time for Tare Viewer."))
			return

		serial_number = checked_serial_numbers[0]
		dialog = TareViewerDialog(serial_number, self.folder_content, parent=self)
		dialog.exec()

	def open_json_edit_dialog(self):
		r"""
		Open a dialog to edit metadata of the selected keyfiles.
		Update the table row and the metadata.json file after editing is completed .
		"""
		checked_serial_numbers = self.get_checked_serial_numbers()
		if not checked_serial_numbers:
			QMessageBox.warning(self, self.tr("Error"), self.tr("No keyfile selected for edit."))
			return

		metadata_list = [
			self.folder_content.read_metadata(sn)
			for sn in checked_serial_numbers
		]

		dialog = MetadataEditor(checked_serial_numbers, metadata_list, parent=self)
		if dialog.exec_() == QDialog.DialogCode.Accepted:
			for sn, updated_metadata in dialog.result_metadata.items():
				self.folder_content.update_metadata(sn, updated_metadata)
				self.update_table_row([sn])
		self.reset_all_checkboxes()

	def open_column_configurator(self):
		r"""
		Open a dialog to configure table columns.
		Save the selected columns to config.json and refresh the table and filter in the UI.
		"""

		serial_numbers = []
		for row in range(self.ui.tableWidget.rowCount()):
			serial_number = self.ui.tableWidget.item(row, 2).data(Qt.ItemDataRole.UserRole + 2)
			serial_numbers.append(serial_number)

		dialog = ColumnConfigurator(self.custom_columns, serial_numbers, self.folder_content, parent=self)
		if dialog.exec_() == QDialog.DialogCode.Accepted:
			self.custom_columns = dialog.selected_columns

			self.config_manager.custom_columns = self.custom_columns
			self.config_manager.save_config()

			self.setup_table()
			self.setup_filter_dockwidget()

	def save_as_json(self):
		r"""
		Save the contents of the table to 'metadata.json' file inside each corresponding keyfile directory.
		If the JSON file exists, update it; if it does not exist, create and save a new file.
		"""

		table = self.ui.tableWidget
		if table.state() == QAbstractItemView.State.EditingState:
			editor = QApplication.focusWidget()
			if editor is not None and table.isAncestorOf(editor):
				table.commitData(editor)
				table.closeEditor(editor, QAbstractItemDelegate.EndEditHint.NoHint)

		read_only_columns = {
			"Status", "Serial Number", "Sensor Name", "Last Edit Date",
			"Sensor Length (m)", "IoR", "Calibration Factor"
		}

		for row in range(table.rowCount()):
			serial_number = table.item(row, 2).data(Qt.ItemDataRole.UserRole + 2)

			if self.check_activation_status(serial_number) == ActivationStatus.ACTIVATED:
				keyfile_path = os.path.join(self.directory1, serial_number)
			elif self.check_activation_status(serial_number) == ActivationStatus.DEACTIVATED:
				keyfile_path = os.path.join(self.directory2, serial_number)
			else:
				continue

			if not os.path.isdir(keyfile_path):
				continue

			meta_json_path = os.path.join(keyfile_path, "metadata.json")
			meta_data = {}

			if os.path.exists(meta_json_path):
				with open(meta_json_path, "r", encoding="utf-8") as f:
					try:
						existing_data = json.load(f)
					except json.JSONDecodeError:
						existing_data = {}
			else:
				existing_data = {}

			for col in range(table.columnCount()):
				header_item = table.horizontalHeaderItem(col)
				field_name = header_item.data(Qt.ItemDataRole.UserRole)
				if field_name in read_only_columns:
					continue

				item = table.item(row, col)
				if item and item.text().strip():
					meta_data[field_name] = item.text().strip()
				elif field_name in existing_data:
					del existing_data[field_name]

			existing_data.update(meta_data)

			with open(meta_json_path, "w", encoding="utf-8") as f:
				json.dump(existing_data, f, indent=4, ensure_ascii=False)

	def export_table_as_csv(self):
		r"""
		Export the table as a CSV file, following the current visual column order.
		"""
		csv_path, _ = QFileDialog.getSaveFileName(
			self,
			"Export table as CSV File",
			"",
			"CSV Files (*.csv);;All Files (*)"
		)
		
		if not csv_path:
			return
		
		separator, ok = QInputDialog.getText(
			self,
			"Separator Selection",
			"Please enter the separating character (leave empty for using tab as separator):",
			text=""
		)
		if not ok:
			return
		if separator == "":
			separator = "	"
		try:
			header_view = self.ui.tableWidget.horizontalHeader()
			column_count = self.ui.tableWidget.columnCount()
			visual_order = [header_view.logicalIndex(i) for i in range(column_count)]
			headers = []
			columns_to_export = []
			for visual_col in visual_order:
				if self.ui.tableWidget.isColumnHidden(visual_col):
					continue
				header_item = self.ui.tableWidget.horizontalHeaderItem(visual_col)
				header_text = header_item.text() if header_item else ""
				if header_text == " " or header_text.lower() == "status":
					continue
				headers.append(header_text)
				columns_to_export.append(visual_col)
			
			if not os.path.exists(os.path.dirname(csv_path)):
				os.makedirs(os.path.dirname(csv_path))
			with codecs.open(csv_path, "w", "utf-8") as csv_file:
				csv_file.write(separator.join(headers) + "\n")
				for row in range(self.ui.tableWidget.rowCount()):
					if self.ui.tableWidget.isRowHidden(row):
						continue
					row_data = []
					for col in columns_to_export:
						item = self.ui.tableWidget.item(row, col)
						row_data.append(item.text() if item else "")
					csv_file.write(separator.join(row_data) + "\n")
		
		except Exception as e:
			QMessageBox.warning(self, self.tr("Export Failed"), self.tr("An error occurred: {e}").format(e=e))

	def _get_version_info(self):
		"""Read build-time version metadata, falling back to Git when running from source."""
		try:
			with open(resource_path('resources/about.json'), 'r', encoding='utf-8') as about_file:
				about_data = json.load(about_file)
			build_version = about_data.get("version")
			build_date = about_data.get("release_date")
			if isinstance(build_version, str) and build_version.strip() and \
					isinstance(build_date, str) and build_date.strip():
				return build_version.strip(), build_date.strip()
		except (OSError, json.JSONDecodeError, AttributeError):
			pass

		try:
			git_version = subprocess.check_output(
				["git", "describe", "--tags"], stderr=subprocess.STDOUT
			).decode().strip()
			return git_version, "running from source, not an official release"
		except Exception:
			return "Unknown", "Unknown"

	def open_search_replace_dialog(self):
		r"""
		Open the Search and Replace dialog to allow searching and modifying cell contents.
		"""
		dialog = SearchAndReplaceDialog(self.ui.tableWidget, parent=self)
		dialog.exec_()

	def show_about_dialog(self):
		r"""
		Open a dialog displaying information about the software.
		"""
		version, release_date = self._get_version_info()

		dialog = QDialog(self)
		dialog.setWindowTitle(self.tr("About"))
		dialog.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)
		layout = QVBoxLayout(dialog)
		svg_logo = QSvgWidget(resource_path('resources/foskeyman_logo_long.svg'))
		layout.addWidget(svg_logo, alignment=Qt.AlignmentFlag.AlignCenter)
		info_label = QLabel(self.tr("Version: {version}\nRelease Date: {release_date}").format(version=version, release_date=release_date))
		info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
		layout.addWidget(info_label)
		author_label = QLabel(self.tr("Authors:") + "\nBertram Richter\nXiaoli Song")
		author_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
		layout.addWidget(author_label)
		copyright_label = QLabel(f"Copyright:\nInstitut für Massivbau\nTechnische Universität Dresden")
		copyright_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
		layout.addWidget(copyright_label)
		license_label = QLabel(
			self.tr("License:\nThis software is licensed under the GNU General Public License (GPL) Version 3, 29 June 2007.")
			)
		license_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
		license_label.setWordWrap(True)
		layout.addWidget(license_label)
		dialog.setLayout(layout)
		dialog.exec_()

	def keyfile_import(self):
		r"""
		Import selected .od6pkg keyfiles as extracted folders into the deactivated directory.
		Conflicts are handled based on user choice.
		"""
		file_paths, _ = QFileDialog.getOpenFileNames(
			self,
			self.tr("Select .od6pkg Files to Import"),
			"",
			self.tr("OD6 Package Files (*.od6pkg)")
		)

		if not file_paths:
			return

		progress = None

		try:
			for i, source_path in enumerate(file_paths):
				item_name = os.path.basename(source_path)
				base_name = os.path.splitext(item_name)[0]
				final_target_path = os.path.join(self.directory2, base_name)

				check_path_dir2 = os.path.join(self.directory2, base_name)
				check_path_dir1 = os.path.join(self.directory1, base_name)

				conflict_path = None
				if os.path.exists(check_path_dir2):
					conflict_path = check_path_dir2
				elif os.path.exists(check_path_dir1):
					conflict_path = check_path_dir1

				if conflict_path:
					if progress is not None:
						progress.hide()
						QApplication.processEvents()
					user_choice = QMessageBox.question(
						self,
						self.tr("Confirm Import Overwrite"),
						self.tr(
							"All content in the local key file '%s' will be replaced and cannot be restored. "
							"Are you sure you want to continue?"
						) % base_name,
						QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
						QMessageBox.StandardButton.No
					)
					if user_choice != QMessageBox.StandardButton.Yes:
						continue

				if progress is None:
					progress = QProgressDialog(
						self.tr("Importing keyfiles..."), self.tr("Cancel"), 0, len(file_paths), self
					)
					progress.setWindowModality(Qt.WindowModality.WindowModal)
					progress.setMinimumDuration(0)
					progress.setWindowTitle(self.tr("Progress"))

				progress.show()
				progress.setValue(i)
				QApplication.processEvents()
				if progress.wasCanceled():
					break

				if conflict_path:
					shutil.rmtree(conflict_path)

				try:
					with zipfile.ZipFile(source_path, 'r') as zip_ref:
						zip_ref.extractall(final_target_path)
				except zipfile.BadZipFile:
					QMessageBox.warning(
						self,
						self.tr("Invalid File"),
						self.tr("File '{item_name}' is not a valid .od6pkg archive and will be skipped.").format(item_name=item_name)
					)
					continue

			if progress is not None:
				progress.setValue(len(file_paths))

			# QMessageBox.information(
			# 	self,
			# 	self.tr("Success"),
			# 	self.tr("Selected keyfiles have been imported to the deactivated directory.")
			# )
		except Exception as e:
			if progress is not None:
				progress.close()
			QMessageBox.critical(self, self.tr("Error"), self.tr("An error occurred: {e}").format(e=e))

		self.setup_table()

	def _create_archive_with_directories(self, source_folder, archive_path):
		r"""
		Create an archive while preserving the directory structure, including empty directories.
		"""
		with zipfile.ZipFile(archive_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
			for root, dirs, files in os.walk(source_folder):
				dirs.sort()
				files.sort()

				relative_root = os.path.relpath(root, start=source_folder)
				if relative_root != '.':
					archive_root = relative_root.replace(os.sep, '/')
					zipf.writestr(archive_root + '/', '')

				for file_name in files:
					file_path = os.path.join(root, file_name)
					arcname = os.path.relpath(file_path, start=source_folder)
					arcname = arcname.replace(os.sep, '/')
					zipf.write(file_path, arcname)

	def keyfile_export(self):
		r"""
		Export selected keyfiles from activated or deactivated directories to an external directory.
		Compress each keyfile folder into .od6pkg format.
		"""
		checked_serial_numbers = self.get_checked_serial_numbers()
		if not checked_serial_numbers:
			QMessageBox.warning(self, self.tr("Error"), self.tr("No keyfile selected for export."))
			return

		export_path = QFileDialog.getExistingDirectory(self, self.tr("Select Export Directory"))
		if not export_path:
			return

		progress = None

		for i, serial_number in enumerate(checked_serial_numbers):
			source_folder = None
			if self.check_activation_status(serial_number) == ActivationStatus.ACTIVATED:
				source_folder = os.path.join(self.directory1, serial_number)
			elif self.check_activation_status(serial_number) == ActivationStatus.DEACTIVATED:
				source_folder = os.path.join(self.directory2, serial_number)

			if not source_folder or not os.path.exists(source_folder):
				QMessageBox.warning(self, self.tr("Error"),
									self.tr("Source folder for keyfile {serial_number} does not exist.").format(serial_number=serial_number))
				continue

			od6pkg_path = os.path.join(export_path, f"{serial_number}.od6pkg")

			archive_exists = os.path.exists(od6pkg_path)
			if archive_exists:
				if progress is not None:
					progress.hide()
					QApplication.processEvents()
				user_choice = QMessageBox.question(
					self,
					self.tr("Conflict Detected"),
					self.tr("The file '{serial_number}.od6pkg' already exists. Overwrite?").format(serial_number=serial_number),
					QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
					QMessageBox.StandardButton.No
				)
				if user_choice != QMessageBox.StandardButton.Yes:
					continue

			if progress is None:
				progress = QProgressDialog(
					self.tr("Exporting keyfiles..."), self.tr("Cancel"), 0, len(checked_serial_numbers), self
				)
				progress.setWindowModality(Qt.WindowModality.WindowModal)
				progress.setMinimumDuration(0)
				progress.setWindowTitle(self.tr("Progress"))

			progress.show()
			progress.setValue(i)
			QApplication.processEvents()
			if progress.wasCanceled():
				break

			if archive_exists:
				os.remove(od6pkg_path)

			try:
				self._create_archive_with_directories(source_folder, od6pkg_path)
				logging.info(f"Keyfile {serial_number} exported and packaged to {od6pkg_path}.")
			except Exception as e:
				QMessageBox.warning(self, self.tr("Error"),
									self.tr("Failed to export keyfile {serial_number}: {e}").format(serial_number=serial_number, e=e))

		if progress is not None:
			progress.setValue(len(checked_serial_numbers))
		# QMessageBox.information(self, self.tr("Success"), self.tr("Selected keyfiles exported successfully."))
		self.reset_all_checkboxes()

	def delete_keyfile(self):
		r"""
		Delete selected keyfiles and move them to trash directory.
		"""
		checked_serial_numbers = self.get_checked_serial_numbers()
		if not checked_serial_numbers:
			QMessageBox.warning(self, self.tr("Warning"), self.tr("No keyfile selected for deletion."))
			return

		confirm = QMessageBox.question(
			self,
			self.tr("Confirm Deletion"),
			self.tr("Are you sure you want to delete the selected keyfiles?"),
			QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
		)
		if confirm != QMessageBox.StandardButton.Yes:
			return

		for serial in checked_serial_numbers:
			self.key_handler.delete_key(serial)

		self.setup_table()

	def open_trash_manage_dialog(self):
		"""
		Open a dialog that displays deleted keyfiles and allows user to restore or permanently delete them.
		"""
		dialog = TrashManager(self.key_handler, parent=self)
		dialog.exec()
		self.setup_table()

	def open_setting_dialog(self):
		r"""
		Open a dialog for selecting two directories.
		If valid, initialize KeyHandler and FolderContent, and save the paths to the config.json file.
		"""
		dialog = QDialog(self)
		open_ui = Ui_Open()
		open_ui.setupUi(dialog)
		self.config_manager.open_ui = open_ui
		open_ui.acBrowseButton.clicked.connect(lambda: self.config_manager.select_directory1(dialog, open_ui))
		open_ui.deacBrowseButton.clicked.connect(lambda: self.config_manager.select_directory2(dialog, open_ui))
		open_ui.trashBrowseButton.clicked.connect(lambda: self.config_manager.select_directory3(dialog, open_ui))

		dialog.setWindowFlags(dialog.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)
		dialog.setWindowTitle(self.tr("Directory Settings"))
		# Pre-fill the input fields if the directories have already been selected previously
		if self.directory1 and self.directory2 and self.directory3:
			open_ui.acLineEdit.setText(self.directory1)
			open_ui.deacLineEdit.setText(self.directory2)
			open_ui.trashLineEdit.setText(self.directory3)

		open_ui.confirmButton.clicked.connect(lambda: self.config_manager.confirm_directory_selection(dialog, open_ui))
		open_ui.cancelButton.clicked.connect(dialog.reject)
		if dialog.exec_():
			if self.config_manager.directory1 and self.config_manager.directory2 and self.config_manager.directory3:
				self.directory1 = self.config_manager.directory1
				self.directory2 = self.config_manager.directory2
				self.directory3 = self.config_manager.directory3
				# self.custom_columns = self.config_manager.custom_columns
				self.config_manager.save_config()
				self.initialize_handlers()
	
	def initialize_handlers(self):
		r"""
		Initialize KeyHandler and FolderContent based on the selected directory paths.
		If success, set up the table for further operations.
		"""
		self.key_handler = KeyHandler(self.directory1, self.directory2, self.directory3)
		if not self.key_handler.check_directories():
			QMessageBox.warning(self, self.tr("Error"), self.tr("Directory validation failure"))
			return
		self.folder_content = FolderContent(self.directory1, self.directory2)
		self.setup_table()
		self.setup_filter_dockwidget()

	def rename_sensor_name(self):
		r"""
		Rename the sensor name. Only work for the first selected entry.
		"""
		serial_numbers = self.get_checked_serial_numbers()
		if not serial_numbers:
			return
		serial_number = serial_numbers[0]
		row = None
		for r in range(self.ui.tableWidget.rowCount()):
			if self.ui.tableWidget.item(r, 2) and self.ui.tableWidget.item(r, 2).text() == serial_number:
				row = r
				break
		sensor_name = self.ui.tableWidget.item(row, 3).text()
		if sensor_name:
			dialog = RenameSensor(serial_number, sensor_name, parent=self)
			if dialog.exec_() == QDialog.DialogCode.Accepted:
				new_name = dialog.get_new_sensor_name()
				self.folder_content.edit_sensor_name_for_key(serial_number, new_name)
				logging.info(f"Sensor name updated for Serial Number {serial_number}: {sensor_name} -> {new_name}")
				self.update_table_row([serial_number])
		self.reset_all_checkboxes()
	
	def check_activation_status(self, serial_number):
		r"""
		Check the activation status for a given serial number.
		\param serial_number (str): The serial number to check.
		\return (ActivationStatus): The activation status of the given serial number, or None if not found.
		"""
		for row in range(self.ui.tableWidget.rowCount()):
			if self.ui.tableWidget.item(row, 2).data(Qt.ItemDataRole.UserRole + 2) == serial_number:
				activation_item = self.ui.tableWidget.item(row, 1)
				activation_status = activation_item.data(Qt.ItemDataRole.UserRole + 1)
				return activation_status
		return None
	
	def get_checked_serial_numbers(self):
		r"""Retrieve serial numbers for rows where the checkbox is checked.	"""
		serial_numbers = []
		for row in range(self.ui.tableWidget.rowCount()):
			checkbox_item = self.ui.tableWidget.item(row, 0)
			if checkbox_item and checkbox_item.checkState() == Qt.CheckState.Checked:
				serial_number = self.ui.tableWidget.item(row, 2).data(Qt.ItemDataRole.UserRole + 2)
				serial_numbers.append(serial_number)
		return serial_numbers
	
	def reset_all_checkboxes(self):
		r"""Reset all checkboxes in the table to an unchecked state."""
		for row in range(self.ui.tableWidget.rowCount()):
			checkbox_item = self.ui.tableWidget.item(row, 0)
			if checkbox_item and checkbox_item.flags() & Qt.ItemFlag.ItemIsUserCheckable:
				checkbox_item.setCheckState(Qt.CheckState.Unchecked)
	
	def open_filter_widget(self):
		r"""Control visibility of filter widget"""
		self.ui.filterDockWidget.setVisible(not self.ui.filterDockWidget.isVisible())

	def open_info_widget(self):
		r"""Control visibility of extra information widget"""
		self.ui.infoDockWidget.setVisible(not self.ui.infoDockWidget.isVisible())

	def open_search_widget(self):
		r"""Control visibility of full text search widget"""
		self.ui.searchDockWidget.setVisible(not self.ui.searchDockWidget.isVisible())

	def table_cell_info(self, row, column):
		r"""
		Display relevant information on the right side panel for the selected table cell.
		\param row (int): The row index of the selected table cell.
		\param column (int): The column index of the selected table cell.
		"""
		if column == 0 or column == 1:
			return
		if self.ui.tableWidget.item(row, 2).data(Qt.ItemDataRole.UserRole + 2) is None:
			return
		serial_number = self.ui.tableWidget.item(row, 2).data(Qt.ItemDataRole.UserRole + 2)
		user_properties = self.folder_content.read_user_properties(serial_number)
		gage_segment = self.folder_content.read_gage_segment(serial_number)
		od6ref_file = self.folder_content.read_od6ref_file(serial_number)
		output = ""
		if user_properties is not None:
			output += "<h3>user_properties.json</h3>"
			formatted_json = json.dumps(user_properties, indent=4, ensure_ascii=False)
			output += format_json_to_html(formatted_json)
		else:
			output += " "
		if gage_segment is not None:
			output += "<h3>gage_segment.json</h3>"
			formatted_json = json.dumps(gage_segment, indent=4, ensure_ascii=False)
			output += format_json_to_html(formatted_json)
		else:
			output += " "
		if od6ref_file is not None:
			output += "<h3>.od6ref</h3>"
			formatted_json = json.dumps(od6ref_file, indent=4, ensure_ascii=False)
			output += format_json_to_html(formatted_json)
		else:
			output += " "
		self.ui.infoTextBrowser.setHtml(output)

	def setup_table(self):
		r"""
		Set up the table with the necessary headers, styles, and configurations.
		Enables the ability to drag and move columns for custom arrangement.
		Sets certain columns as read-only to prevent unintended modification.
		Populate table with data in metadata.json, and connect a cell click event to display additional information.
		"""
		fixed_columns = [
			' ',
			'Status',
			'Serial Number',
			'Sensor Name'
		]

		custom_columns = self.custom_columns

		fixed_tail_columns = [
			'Last Edit Date',
			'Sensor Length (m)',
			'IoR',
			'Calibration Factor'
		]

		all_columns = fixed_columns + custom_columns + fixed_tail_columns

		self.ui.tableWidget.setColumnCount(len(all_columns))
		self.ui.tableWidget.setHorizontalHeaderLabels([
			' ', self.tr("Status"), self.tr("Serial Number"), self.tr("Sensor Name")
		] + custom_columns + [
			self.tr("Last Edit Date"), self.tr("Sensor Length (m)"),
			'IoR', self.tr("Calibration Factor")
		])

		for i, name in enumerate(all_columns):
			header_item = self.ui.tableWidget.horizontalHeaderItem(i)
			if header_item:
				header_item.setData(Qt.ItemDataRole.UserRole, name)

		self.ui.tableWidget.setStyleSheet("""
			QHeaderView::section {
				background-color: lightgray;
				color: black;
				font-weight: bold;
				height: 30px; 
				border: 1px solid black;
			}
			QTableWidget {
				gridline-color: grey;
			}
			QTableWidget::item:selected {
				background-color: #0078d4;
				color: white;
			}
		""")
		self.ui.tableWidget.setColumnWidth(0, 10)
		self.ui.tableWidget.setColumnWidth(1, 180)

		header = self.ui.tableWidget.horizontalHeader()
		header.setSectionsMovable(True)
		header.setDragEnabled(True)
		header.setDragDropMode(QHeaderView.DragDropMode.DragDrop)
		self.ui.tableWidget.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectItems)
		self.ui.tableWidget.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)


		if self.key_handler is None:
			return

		self.ui.tableWidget.setRowCount(0)
		self.populate_table()

		read_only_columns = [
			'Status', 'Serial Number', 'Sensor Name', 'Last Edit Date',
			'Sensor Length (m)', 'IoR', 'Calibration Factor'
		]
		self.set_columns_read_only(read_only_columns)
		self.set_columns_background_color(read_only_columns)

		self.populate_search_combobox()
		self._building_table = False

	def handle_bulk_edit_item_changed(self, item):
		r"""
		Handle bulk editing by propagating the change from one cell to all other selected cells.
		"""
		if self._building_table or self._bulk_edit_propagating:
			return
		table = self.ui.tableWidget
		selected = table.selectedItems()
		if not selected or len(selected) <= 1:
			return
		if table.currentRow() != item.row() or table.currentColumn() != item.column():
			return
		text = item.text()
		start_col = 4
		end_col = max(table.columnCount() - 4, 4)
		self._bulk_edit_propagating = True
		try:
			for target in selected:
				r = target.row()
				c = target.column()
				if c < start_col or c >= end_col:
					continue
				cell = table.item(r, c)
				if not cell:
					continue
				flags = cell.flags()
				if not (flags & Qt.ItemFlag.ItemIsEditable):
					continue
				if cell is item:
					continue
				cell.setText(text)
		finally:
			self._bulk_edit_propagating = False

	def set_columns_read_only(self, read_only_columns):
		r"""
		Set the specified columns to read-only.
		These columns will still allow user interaction like selection and clicking, but their content will not be editable
		\param columns (List[str]): A list of column header names that should be set to read-only.
		"""
		row_count = self.ui.tableWidget.rowCount()
		column_count = self.ui.tableWidget.columnCount()

		for col in range(column_count):
			header_item = self.ui.tableWidget.horizontalHeaderItem(col)
			name = header_item.data(Qt.ItemDataRole.UserRole)
			if name not in read_only_columns:
				continue
			for row in range(row_count):
				item = self.ui.tableWidget.item(row, col)
				if item:
					item.setFlags(Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled)
	
	def set_columns_background_color(self, read_only_columns):
		r"""
		Apply a light gray background color to the specified columns.
		\param columns (List[str]): A list of column header names to apply the background color.
		"""
		row_count = self.ui.tableWidget.rowCount()
		column_count = self.ui.tableWidget.columnCount()

		for col in range(column_count):
			header_item = self.ui.tableWidget.horizontalHeaderItem(col)
			name = header_item.data(Qt.ItemDataRole.UserRole)
			if name not in read_only_columns:
				continue
			for row in range(row_count):
				item = self.ui.tableWidget.item(row, col)
				if item:
					item.setBackground(QBrush(QColor(245, 245, 245)))

	def populate_table(self):
		r"""
		Load activated and deactivated keys, set their status, and fill in all related metadata fields.
		"""
		self.ui.tableWidget.setSortingEnabled(False)

		activated_keys = set(self.key_handler.read_keys('activated'))
		deactivated_keys = set(self.key_handler.read_keys('deactivated'))

		keys_with_status = [(key, "Activated") for key in activated_keys] + \
						   [(key, "Deactivated") for key in deactivated_keys]

		self.ui.tableWidget.setRowCount(len(keys_with_status))

		for row_idx, (key, status) in enumerate(keys_with_status):
			total_cols = self.ui.tableWidget.columnCount()

			for col in range(total_cols):
				if self.ui.tableWidget.item(row_idx, col) is None:
					self.ui.tableWidget.setItem(row_idx, col, QTableWidgetItem())

			if status == 'Activated':
				activation_status = ActivationStatus.ACTIVATED
				self.ui.tableWidget.setCellWidget(row_idx, 1, self.create_status_button('Activated'))
			else:
				activation_status = ActivationStatus.DEACTIVATED
				self.ui.tableWidget.setCellWidget(row_idx, 1, self.create_status_button('Deactivated'))

			activation_item = self.ui.tableWidget.item(row_idx, 1)
			activation_item.setData(Qt.ItemDataRole.DisplayRole, activation_status.value)
			activation_item.setForeground(Qt.GlobalColor.transparent)
			activation_item.setData(Qt.ItemDataRole.UserRole + 1, activation_status)

			check_item = self.ui.tableWidget.item(row_idx, 0)
			check_item.setCheckState(Qt.CheckState.Unchecked)

			metadata = self.folder_content.read_metadata(key)

			self.ui.tableWidget.item(row_idx, 2).setText(key)
			self.ui.tableWidget.item(row_idx, 2).setData(Qt.ItemDataRole.UserRole + 2, key)

			self.ui.tableWidget.item(row_idx, 3).setText(self.folder_content.read_sensor_name_for_key(key))

			edit_date = self.folder_content.get_last_edit_date(key)
			edit_date_str = edit_date.strftime("%Y-%m-%d") if edit_date else ""

			last_edit_idx = self.ui.tableWidget.columnCount() - 4
			sensor_len_idx = self.ui.tableWidget.columnCount() - 3
			ior_idx = self.ui.tableWidget.columnCount() - 2
			calibration_factor_idx = self.ui.tableWidget.columnCount() - 1

			self.ui.tableWidget.item(row_idx, last_edit_idx).setText(edit_date_str)

			sensor_length = self.folder_content.read_sensor_length_for_key(key)
			sensor_length_item = self.ui.tableWidget.item(row_idx, sensor_len_idx)
			sensor_length_item.setData(
				Qt.ItemDataRole.DisplayRole,
				float(sensor_length) if sensor_length is not None else None
			)

			ior = self.folder_content.read_ior_for_key(key)
			self.ui.tableWidget.item(row_idx, ior_idx).setData(
				Qt.ItemDataRole.DisplayRole,
				float(ior) if ior is not None else None
			)

			calibration_factor = self.folder_content.read_calibration_factor_for_key(key)
			self.ui.tableWidget.item(row_idx, calibration_factor_idx).setData(
				Qt.ItemDataRole.DisplayRole,
				float(calibration_factor) if calibration_factor is not None else None
			)

			for i, col_name in enumerate(self.custom_columns):
				col_idx = 4 + i
				value = metadata.get(col_name, "")
				self.ui.tableWidget.item(row_idx, col_idx).setText(value)

		self.ui.tableWidget.setSortingEnabled(True)

	def create_status_button(self, status):
		r"""
		Creates a colored QPushButton based on its activation status.
		The button will be colored differently depending on whether the status is 'Activated' or
		'Deactivated'. The button is not clickable and will display the status text.
		\param status (str): The activation status ('Activated', 'Deactivated').
		\return (QWidget): A QWidget containing the styled QPushButton for status display.
		"""
		status_translation_map = {
			'Activated': self.tr("Activated"),
			'Deactivated': self.tr("Deactivated"),
		}
		translated_status = status_translation_map[status]
		button = QPushButton(translated_status)
		button.setFixedSize(QSize(120, 20))
		button.setEnabled(False)
		# green
		if status == 'Activated':
			button.setStyleSheet("""
				background-color: #228B22;
				color: white;
				border-radius: 10px;
				font-weight: bold;
			""")
		# grey
		elif status == 'Deactivated':
			button.setStyleSheet("""
				background-color: #D3D3D3;
				color: black;
				border-radius: 10px;
				font-weight: bold;
			""")

		container = QWidget()
		layout = QHBoxLayout()
		layout.addWidget(button)
		layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
		layout.setContentsMargins(0, 0, 0, 0)
		container.setLayout(layout)
		return container
	
	def toggle_activation(self):
		r"""
		Activate the selected items (checkbox is checked) in the table.
		For valid items, the keyfile moved from deactivated directory to activate directory.
		Upon successful activation, the item's status is updated to 'Activated' and the status button is turn green.
		"""
		for i in range(self.ui.tableWidget.rowCount()):
			check_item = self.ui.tableWidget.item(i, 0)
			activation_item = self.ui.tableWidget.item(i, 1)
			serial_number = self.ui.tableWidget.item(i, 2).data(Qt.ItemDataRole.UserRole + 2)
			if check_item.checkState() == Qt.CheckState.Checked:
				success = self.key_handler.activate_key(serial_number)
				if success:
					activation_item.setData(Qt.ItemDataRole.UserRole + 1, ActivationStatus.ACTIVATED)
					self.ui.tableWidget.setCellWidget(i, 1, self.create_status_button('Activated'))
				check_item.setCheckState(Qt.CheckState.Unchecked)
	
	def toggle_deactivation(self):
		r"""
		Deactivate the selected item (checkbox is checked) in the table.
		For valid items, the keyfile moved from the activated directory to the deactivated directory.
		Upon successful deactivation, the item's status is updated to 'Deactivated', and the status button turns grey.
		"""
		for i in range(self.ui.tableWidget.rowCount()):
			check_item = self.ui.tableWidget.item(i, 0)
			activation_item = self.ui.tableWidget.item(i, 1)
			serial_number = self.ui.tableWidget.item(i, 2).data(Qt.ItemDataRole.UserRole + 2)
			if check_item.checkState() == Qt.CheckState.Checked:
				success = self.key_handler.deactivate_key(serial_number)
				if success:
					activation_item.setData(Qt.ItemDataRole.UserRole + 1, ActivationStatus.DEACTIVATED)
					self.ui.tableWidget.setCellWidget(i, 1, self.create_status_button('Deactivated'))
				check_item.setCheckState(Qt.CheckState.Unchecked)
	
	def switch_language(self, language):
		r"""
		Switch the UI language and save it to the configuration file.
		\param language (str): The target language, either 'English' or 'German'.
		"""
		if language == 'german':
			self.qt_translator.load('qtbase_de', QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath))
			QApplication.instance().installTranslator(self.qt_translator)
			# self.translator.load(os.path.join(os.path.dirname(__file__), '../resources/translations/Translate_DE.qm'))
			translation_path = resource_path('resources/translations/Translate_DE.qm')
			self.translator.load(translation_path)
			QApplication.instance().installTranslator(self.translator)
		elif language == 'english':
			QApplication.instance().removeTranslator(self.qt_translator)
			QApplication.instance().removeTranslator(self.translator)
		self.populate_search_combobox()
		self.ui.retranslateUi(self)
		self.config_manager.language = language
		self.config_manager.save_config()
		self.setup_table()
		self.setup_filter_dockwidget()

	def exit_application(self):
		r"""Method to handle application exit."""
		self.save_current_column_order()
		QCoreApplication.instance().quit()

	def closeEvent(self, event):
		"""Triggered when user clicks X to close the window."""
		self.save_current_column_order()
		event.accept()

	def save_current_column_order(self):
		r"""
		Save the current order of custom columns based on the table's visual layout (only applies to customized columns;
		fixed columns are not affected). Update the configuration and write the new column order to config.json.
		"""
		header = self.ui.tableWidget.horizontalHeader()
		total_columns = self.ui.tableWidget.columnCount()

		ordered_column_names = []
		for visual_pos in range(total_columns):
			logical_index = header.logicalIndex(visual_pos)
			header_item = self.ui.tableWidget.horizontalHeaderItem(logical_index)
			if header_item:
				column_name = header_item.text()
				ordered_column_names.append(column_name)

		ordered_custom_columns = []
		for name in ordered_column_names:
			if name in self.custom_columns:
				ordered_custom_columns.append(name)

		self.custom_columns = ordered_custom_columns
		self.config_manager.custom_columns = self.custom_columns
		self.config_manager.save_config()

	def open_documentation(self):
		r"""Open the Doxygen generated documentation web page."""
		documentation_url = "https://tud-imb.github.io/fosKeyMan/"
		webbrowser.open(documentation_url)
	
	def populate_search_combobox(self):
		r"""
		Populate QComboBox with the keyfiles.
		"""
		self.ui.searchComboBox.clear()
		self.ui.searchComboBox.addItem(self.tr("Search Selected"))
		keyfiles = set()
		for row in range(self.ui.tableWidget.rowCount()):
			serial_number = self.ui.tableWidget.item(row, 2).data(Qt.ItemDataRole.UserRole + 2)
			if serial_number:
				keyfiles.add(serial_number)
		for key in sorted(keyfiles):
			self.ui.searchComboBox.addItem(key)

	def execute_search(self):
		r"""
		Perform search based on the selected key item in the comboBox and display the results in TextBrowser.
		"""
		key = self.ui.searchComboBox.currentText()
		if key == self.tr("Search Selected"):
			key = None
		search_term = self.ui.searchLineEdit.text()
		if not search_term:
			self.ui.searchTextBrowser.setPlainText(self.tr("Search term cannot be empty. Please enter a search term."))
			return
		search_results = self.folder_content.full_text_search(search_term, key)
		self.ui.searchTextBrowser.clear()
		if search_results:
			# self.ui.searchTextBrowser.append("Search Results:\n")
			for key, match in search_results:
				result_text = f"Keyfile: {key}.zip\n"
				for entry in match:
					result_text += "\n".join([f"{k}: {v}" for k, v in entry.items()]) + "\n"
				result_text += "\n\n"
				self.ui.searchTextBrowser.append(result_text)
		else:
			self.ui.searchTextBrowser.setPlainText(self.tr("No results found."))

	def update_table_row(self, serial_numbers):
		r"""
		Update specific rows in the table given a list of serial numbers.
		\param serial_numbers (List[str]): A list of serial numbers for the rows to be updated.
		"""
		for serial_number in serial_numbers:
			row_index = None

			for row in range(self.ui.tableWidget.rowCount()):
				item = self.ui.tableWidget.item(row, 2)
				if item and item.data(Qt.ItemDataRole.UserRole + 2) == serial_number:
					row_index = row
					break

			if row_index is None:
				continue

			if serial_number in self.key_handler.read_keys('activated'):
				activation_status = ActivationStatus.ACTIVATED
				self.ui.tableWidget.setCellWidget(row_index, 1, self.create_status_button('Activated'))
			elif serial_number in self.key_handler.read_keys('deactivated'):
				activation_status = ActivationStatus.DEACTIVATED
				self.ui.tableWidget.setCellWidget(row_index, 1, self.create_status_button('Deactivated'))
			else:
				continue

			activation_item = self.ui.tableWidget.item(row_index, 1)
			activation_item.setData(Qt.ItemDataRole.UserRole + 1, activation_status)

			check_item = self.ui.tableWidget.item(row_index, 0)
			check_item.setCheckState(Qt.CheckState.Unchecked)

			metadata = self.folder_content.read_metadata(serial_number)

			self.ui.tableWidget.item(row_index, 2).setText(serial_number)
			self.ui.tableWidget.item(row_index, 2).setData(Qt.ItemDataRole.UserRole + 2, serial_number)

			self.ui.tableWidget.item(row_index, 3).setText(self.folder_content.read_sensor_name_for_key(serial_number))

			edit_date = self.folder_content.get_last_edit_date(serial_number)
			edit_date_str = edit_date.strftime("%Y-%m-%d") if edit_date else ""
			last_edit_idx = self.ui.tableWidget.columnCount() - 4
			self.ui.tableWidget.item(row_index, last_edit_idx).setText(edit_date_str)

			sensor_length = self.folder_content.read_sensor_length_for_key(serial_number)
			sensor_len_idx = self.ui.tableWidget.columnCount() - 3
			sensor_length_item = self.ui.tableWidget.item(row_index, sensor_len_idx)
			sensor_length_item.setData(
				Qt.ItemDataRole.DisplayRole,
				float(sensor_length) if sensor_length is not None else None
			)

			ior = self.folder_content.read_ior_for_key(serial_number)
			self.ui.tableWidget.item(row_index, self.ui.tableWidget.columnCount() - 2).setData(
				Qt.ItemDataRole.DisplayRole,
				float(ior) if ior is not None else None
			)

			calibration_factor = self.folder_content.read_calibration_factor_for_key(serial_number)
			self.ui.tableWidget.item(row_index, self.ui.tableWidget.columnCount() - 1).setData(
				Qt.ItemDataRole.DisplayRole,
				float(calibration_factor) if calibration_factor is not None else None
			)

			if metadata:
				for i, col_name in enumerate(self.custom_columns):
					col_idx = 4 + i
					value = metadata.get(col_name, "")
					self.ui.tableWidget.item(row_index, col_idx).setText(value)


def file_path(relative_path):
	r"""
	Join the base directory with the given relative path to generate an absolute path.
	This function determines the base directory based on whether the application is running
	in a frozen state (e.g., when packaged with PyInstaller) or in a regular environment.
	\param relative_path (str): The relative path to the target file or directory.
	\return (str): The absolute path to the target file or directory.
	"""
	if getattr(sys, 'frozen', False):
		base_dir = os.path.dirname(sys.executable)
	else:
		base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
	return os.path.join(base_dir, relative_path)


def resource_path(relative_path):
	r"""
	Similar to file_path, it generates the absolute path to a resource.
	If the application is frozen (e.g., packaged with PyInstaller), it uses the _MEIPASS directory.
	\param relative_path (str): The relative path to the resource.
	\return (str): The absolute path to the resource.
	"""
	if getattr(sys, 'frozen', False):
		base_dir = sys._MEIPASS
	else:
		base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
	return os.path.join(base_dir, relative_path)


def main():
	r"""Initialize and run the application."""
	app = QApplication(sys.argv)
	window = MainWindow()
	window.show_and_check_config()
	sys.exit(app.exec_())
