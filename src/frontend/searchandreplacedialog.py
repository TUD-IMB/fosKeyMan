from PySide6.QtWidgets import QDialog, QMessageBox
from PySide6.QtCore import Qt
from frontend.ui.uisearchandreplace import Ui_searchandreplace


class SearchAndReplaceDialog(QDialog):
	r"""
	Logic for the Search and Replace dialog.
	"""
	def __init__(self, table_widget, parent=None):
		r"""
		Initialize the dialog.
		\param table_widget (QTableWidget): Reference to the main table for data access.
		\param parent (QWidget, optional): Parent widget.
		"""
		super().__init__(parent)
		self.ui = Ui_searchandreplace()
		self.ui.setupUi(self)
		self.table_widget = table_widget

		self.setWindowTitle(self.tr("Search and Replace"))
		self.setWindowFlags(
			Qt.WindowType.Dialog |
			Qt.WindowType.WindowCloseButtonHint |
			Qt.WindowType.WindowTitleHint
		)

		self.populate_columns()
		self._search_started = False
		self.ui.find_edit.textChanged.connect(self.reset_search)
		self.ui.column_combo.currentIndexChanged.connect(self.reset_search)

		self.ui.findnext_button.clicked.connect(self.find_next)
		self.ui.replace_button.clicked.connect(self.perform_replace_one)
		self.ui.replaceall_button.clicked.connect(self.perform_replace_all)

	def populate_columns(self):
		r"""
		Fill the column selector with editable metadata columns.
		Skips the fixed columns (first 4) and read-only tail columns.
		"""
		self.ui.column_combo.clear()
		self.ui.column_combo.addItem(self.tr("All metadata columns"), -1)
		total_columns = self.table_widget.columnCount()
		for col in range(4, max(total_columns - 4, 4)):
			header_item = self.table_widget.horizontalHeaderItem(col)
			if header_item:
				self.ui.column_combo.addItem(header_item.text(), col)

	def get_search_columns(self):
		r"""
		Return a list of column indices to search based on user selection.
		"""
		target_column = self.ui.column_combo.currentData()
		if target_column == -1:
			start_col = 4
			end_col = max(self.table_widget.columnCount() - 4, 4)
			return range(start_col, end_col)
		else:
			return [int(target_column)]

	def reset_search(self):
		"""Start a new search at the top when the text or scope changes."""
		self._search_started = False

	def find_next(self):
		r"""
		Search for the next occurrence of the text.
		Wraps around to the start of the table if the end is reached.
		\return (bool): True if found, False otherwise.
		"""
		search_text = self.ui.find_edit.text()
		if not search_text:
			QMessageBox.warning(self, self.tr("Error"), self.tr("Search text cannot be empty."))
			return False

		columns = self.get_search_columns()

		curr_row = self.table_widget.currentRow()
		curr_col = self.table_widget.currentColumn()

		cells_to_check = []
		for r in range(self.table_widget.rowCount()):
			for c in columns:
				cells_to_check.append((r, c))

		if not cells_to_check:
			QMessageBox.information(self, self.tr("Info"), self.tr("No rows/columns to search."))
			return False

		start_index = 0
		if self._search_started and curr_row != -1 and curr_col != -1:
			curr = (curr_row, curr_col)
			found_idx = -1
			for i, (r, c) in enumerate(cells_to_check):
				if (r, c) == curr:
					found_idx = i
					break

			if found_idx != -1:
				start_index = found_idx + 1
			else:
				for i, (r, c) in enumerate(cells_to_check):
					if r > curr_row or (r == curr_row and c > curr_col):
						start_index = i
						break
				else:
					start_index = len(cells_to_check)

		for offset in range(len(cells_to_check)):
			i = (start_index + offset) % len(cells_to_check)
			r, c = cells_to_check[i]
			item = self.table_widget.item(r, c)
			if item and search_text in item.text():
				self.table_widget.clearSelection()
				self.table_widget.setCurrentCell(r, c)
				item.setSelected(True)
				self.table_widget.scrollToItem(item)
				self.table_widget.horizontalScrollBar().setValue(0)
				self._search_started = True
				return True

		QMessageBox.information(self, self.tr("Search"), self.tr("No matches found."))
		return False

	def perform_replace_one(self):
		r"""
		Replace text in the current cell and move to the next match.
		"""
		curr_row = self.table_widget.currentRow()
		curr_col = self.table_widget.currentColumn()

		if curr_row == -1 or curr_col == -1:
			self.find_next()
			return

		item = self.table_widget.item(curr_row, curr_col)
		search_text = self.ui.find_edit.text()
		replace_text = self.ui.replace_edit.text()

		if item and search_text in item.text():
			new_text = item.text().replace(search_text, replace_text)
			item.setText(new_text)
			self.find_next()
		else:
			self.find_next()

	def perform_replace_all(self):
		r"""
		Replace all occurrences within the selected scope and display a summary.
		"""
		search_text = self.ui.find_edit.text()
		replace_text = self.ui.replace_edit.text()

		if not search_text:
			QMessageBox.warning(self, self.tr("Error"), self.tr("Search text cannot be empty."))
			return

		target_column = self.ui.column_combo.currentData()

		replaced_cells = 0

		for row in range(self.table_widget.rowCount()):
			if target_column == -1:
				start_col = 4
				end_col = max(self.table_widget.columnCount() - 4, 4)
				columns = range(start_col, end_col)
			else:
				columns = [int(target_column)]

			for col in columns:
				item = self.table_widget.item(row, col)
				if not item:
					continue
				text = item.text()
				if search_text in text:
					new_text = text.replace(search_text, replace_text)
					if new_text != text:
						item.setText(new_text)
						replaced_cells += 1

		QMessageBox.information(self, self.tr("Search and Replace"),
								self.tr("Replaced content in {count} cells.").format(count=replaced_cells))
		self.accept()
