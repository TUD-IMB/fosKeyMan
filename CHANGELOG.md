# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]


## [v2.1.0 ] – 2025-12-04

### Added
- Tare Viewer module (`TareViewerDialog`) to display stored sensor tare readings using `matplotlib`:
  - Checkable **Display Range** dropdown supporting arbitrary multi-selection of tare subdirectories and **All Data** select-all / deselect-all toggling.
  - Interactive horizontal zooming (`Ctrl` + mouse wheel), panning (mouse wheel or scrollbar), hover location/value readouts, and standard minimize/maximize window controls.
- Search and Replace dialog (`SearchAndReplaceDialog`) for finding and replacing text across all or individual editable metadata columns.
- Bulk editing in the keyfile table: editing one cell while multiple editable cells are selected propagates the change to all selected cells.
- Read-only `IoR` and `Calibration Factor` table columns loaded from `gageSegment.json` and `.od6ref`.
- CSV export for the displayed keyfile table.
- Automatic creation of table columns from available metadata fields.
- Progress dialogs for batch keyfile import and export, plus an overwrite confirmation prompt when importing an existing keyfile.
- Build-time version metadata generation for local standalone builds (`src/utils/generateaboutfile.py`).
- This `CHANGELOG.md` file.

### Changed
- Improved the `Last Edit Date` filter UI with an explicit label and **On/Off** toggle button.
- Completed German translations (`Translate_DE.ts` / `Translate_DE.qm`) and loaded Qt's `qtbase_de` translator for standard dialogs.
- Removed the `brplotviz` dependency for CSV export and updated default export separator, dialog wording, and toolbar icons.
- Updated `About` dialog to display build-time version information.
- Updated user and developer documentation (`README.md`, `doc/README_de.md`, `doc/DevelopmentDocumentation.md`) and `.gitlab-ci.yml` packaging dependencies (`matplotlib`).

### Fixed
- Preserve empty directories when exporting keyfiles to `.od6pkg` archives.
- Commit active cell edits before saving table changes.
- Sort `Sensor Length (m)` values numerically instead of alphabetically.
- Make `Last Edit Date` parsing locale-agnostic and allow searches when edit dates are missing or invalid.
- Fix `MetadataEditor` support for editing multiple keyfiles, custom column saving/filtering, and table setup.
- Fix progress dialog timing, batch conflict handling, and UI responsiveness during sensor overwrite confirmation.

## [v2.0.0] – 2025-04-28

### Added
- Metadata editor dialog (`MetadataEditor`) to add, edit, and delete arbitrary key–value metadata fields.
- Custom table column configuration dialog (`ColumnConfigurator`) with persistent column settings and dynamic filter setup.
- Wildcard matching and edit-date range filtering in the Content Filter panel.
- Keyfile import and export using `.od6pkg` archive format.
- Soft-delete trash management dialog (`TrashManager`) supporting restore, permanent delete, and empty-trash actions.
- Version reporting from `git describe` in the About dialog.
- English (`README.md`), German (`doc/README_de.md`), and developer (`doc/DevelopmentDocumentation.md`) documentation.

### Changed
- Migrated metadata storage from the SQLite database to per-key `metadata.json` files.
- Updated enum references for PySide6 and refreshed translations.

### Removed
- Database-based metadata storage, the `'Save Json'` menu entry, the keyfile table column, and the `Unknown` activation status.

### Fixed
- Filter mismatch after switching interface language.
- Table row deletion bug in `MetadataEditor` and `ColumnConfigurator`.

## [v1.1.0] – 2025-03-08

### Added
- Saving table metadata to per-key `metadata.json` files to enable migration away from the database.
- Sensor length column in the keyfile table.
- Keyfile export and deletion functionality.

## [v1.0.0] – 2025-02-16

### Added
- Initial public release of fosKeyMan for managing Luna ODiSI fiber optic sensor keys.
- Keyfile activation/deactivation, metadata display and editing, filtering, full-text search, and English/German localization.
- Database creation from the connection settings dialog and dynamic window resizing.
- Automated Doxygen documentation workflow.

[Unreleased]: https://gitlab.hrz.tu-chemnitz.de/tud-imb-fos/foskeyman/-/compare/v2.1.0...master
[v2.1.0]: https://gitlab.hrz.tu-chemnitz.de/tud-imb-fos/foskeyman/-/compare/v2.1.0...v2.0.0
[v2.0.0]: https://gitlab.hrz.tu-chemnitz.de/tud-imb-fos/foskeyman/-/compare/v1.1.0...v2.0.0
[v1.1.0]: https://gitlab.hrz.tu-chemnitz.de/tud-imb-fos/foskeyman/-/compare/v1.0.0...v1.1.0
[v1.0.0]: https://gitlab.hrz.tu-chemnitz.de/tud-imb-fos/foskeyman/-/tags/v1.0.0
