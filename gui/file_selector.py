"""
File Selector GUI Component for Log Masking Tool

This module provides a QTreeView-based file selection interface with checkbox functionality
for hierarchical file display and exclusion capabilities as per specification.
"""

from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                            QTreeView, QFileDialog, QLabel, QCheckBox, QMessageBox,
                            QHeaderView, QGroupBox, QSplitter, QFileSystemModel, QApplication)
from PyQt5.QtCore import Qt, pyqtSignal, QModelIndex, QDir, QFileInfo, QTimer, QDirIterator
from PyQt5.QtGui import QStandardItemModel, QStandardItem
from pathlib import Path
from typing import List, Dict, Set, Optional


class FileSelectionModel(QFileSystemModel):
    """
    Custom QFileSystemModel with checkbox functionality for hierarchical file selection
    Implements Qt.Checked, Qt.Unchecked, and Qt.PartiallyChecked states
    """
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._checked_states = {}  # Dict to store checked states: {file_path: int (Qt.CheckState)}
        self._partial_states = set()  # Set to track partially checked directories
        self.setRootPath("")
        self.setFilter(QDir.AllDirs | QDir.Files | QDir.NoDotAndDotDot)
        
    def data(self, index: QModelIndex, role: int = Qt.DisplayRole):
        """Override data method to provide checkbox functionality with partial states"""
        if role == Qt.CheckStateRole and index.column() == 0:
            file_path = self.filePath(index)
            
            # Check if it's explicitly in partial state
            if file_path in self._partial_states:
                return Qt.PartiallyChecked
            
            # Return stored state or default to unchecked
            stored_state = self._checked_states.get(file_path, Qt.Unchecked)
            
            # Double-check: if it's a directory and stored as PartiallyChecked, make sure it's in partial_states
            if stored_state == Qt.PartiallyChecked and file_path not in self._partial_states:
                self._partial_states.add(file_path)
            
            return stored_state
        
        return super().data(index, role)
    
    def setData(self, index: QModelIndex, value, role: int = Qt.EditRole) -> bool:
        """Override setData to handle hierarchical checkbox state changes"""
        if role == Qt.CheckStateRole and index.column() == 0:
            file_path = self.filePath(index)
            
            # Handle tristate checkbox logic for directories
            if self.isDir(index):
                current_state = self._checked_states.get(file_path, Qt.Unchecked)
                
                # Cycle through states: Unchecked -> Checked -> Unchecked
                if current_state == Qt.Unchecked or current_state == Qt.PartiallyChecked:
                    new_value = Qt.Checked
                else:  # Qt.Checked
                    new_value = Qt.Unchecked
            else:
                # For files, use the provided value directly
                new_value = value
            
            # Block signals during hierarchical updates to prevent conflicts
            self.blockSignals(True)
            
            try:
                # Remove from partial states if setting to checked/unchecked
                if new_value != Qt.PartiallyChecked:
                    self._partial_states.discard(file_path)
                
                # Store the Qt.CheckState value
                self._checked_states[file_path] = new_value
                
                # If it's a directory, recursively update children
                if self.isDir(index):
                    self._update_children_simple(file_path, new_value)
                
                # Always update parent directories after any change
                self._update_parents_simple(file_path)
                
            finally:
                self.blockSignals(False)
            
            # Emit signal once at the end and refresh view
            self.dataChanged.emit(index, index, [Qt.CheckStateRole])
            
            # Also emit for the entire tree to refresh all visible items
            root_index = QModelIndex()
            self.dataChanged.emit(root_index, index, [Qt.CheckStateRole])
            
            return True
        
        return super().setData(index, value, role)
    
    def flags(self, index: QModelIndex) -> Qt.ItemFlags:
        """Override flags to make items checkable with tristate support for directories"""
        default_flags = super().flags(index)
        if index.column() == 0:
            flags = default_flags | Qt.ItemIsUserCheckable
            # Add tristate support for directories
            if self.isDir(index):
                flags |= Qt.ItemIsTristate
            return flags
        return default_flags
    
    def _update_children_simple(self, parent_path: str, state: int) -> None:
        """Recursively update check state of all children - simplified version"""
        try:
            parent_obj = Path(parent_path)
            if not (parent_obj.exists() and parent_obj.is_dir()):
                return
            
            # Update all children using pathlib
            for child_path in parent_obj.rglob('*'):
                child_str = str(child_path)
                self._partial_states.discard(child_str)
                self._checked_states[child_str] = state
                
        except (PermissionError, OSError):
            pass  # Skip inaccessible directories
    
    def _update_parents_simple(self, child_path: str) -> None:
        """Update parent directories based on children states"""
        try:
            child_obj = Path(child_path)
            current_parent = child_obj.parent
            
            # Update all parents up to the root
            while current_parent and current_parent != current_parent.parent:  # Stop at filesystem root
                parent_str = str(current_parent)
                
                if not current_parent.exists():
                    break
                
                # Count children states
                children_checked = 0
                children_unchecked = 0 
                children_partial = 0
                children_total = 0
                
                try:
                    for child in current_parent.iterdir():
                        child_str = str(child)
                        children_total += 1
                        
                        child_state = self._checked_states.get(child_str, Qt.Unchecked)
                        
                        if child_str in self._partial_states or child_state == Qt.PartiallyChecked:
                            children_partial += 1
                        elif child_state == Qt.Checked:
                            children_checked += 1
                        else:
                            children_unchecked += 1
                
                except (PermissionError, OSError):
                    break
                
                # Determine parent state based on children
                self._partial_states.discard(parent_str)
                
                if children_partial > 0 or (children_checked > 0 and children_unchecked > 0):
                    # Mixed or partial state
                    self._partial_states.add(parent_str)
                    self._checked_states[parent_str] = Qt.PartiallyChecked
                elif children_checked == children_total and children_total > 0:
                    # All children checked
                    self._checked_states[parent_str] = Qt.Checked
                else:
                    # All children unchecked or no children
                    self._checked_states[parent_str] = Qt.Unchecked
                
                # Move to next parent
                current_parent = current_parent.parent
                
        except (PermissionError, OSError, AttributeError):
            pass
    
    def get_checked_files(self) -> List[str]:
        """Get list of checked file paths (files only, not directories)"""
        checked_files = []
        
        # Return files that are marked as Qt.Checked
        for path, state in self._checked_states.items():
            if state == Qt.Checked:
                path_obj = Path(path)
                if path_obj.exists() and path_obj.is_file():
                    checked_files.append(path)
        
        return checked_files
    
    def get_all_files_from_checked_items(self) -> List[str]:
        """Get all files including those in checked directories"""
        all_files = set()  # Use set to automatically prevent duplicates
        
        # Get all checked items
        for path, state in self._checked_states.items():
            if state == Qt.Checked:
                path_obj = Path(path)
                if path_obj.exists() and path_obj.is_file():
                    # Only add files directly, don't expand directories here
                    all_files.add(path)
        
        return list(all_files)
    
    def add_root_path(self, path: str) -> None:
        """Add a root path (placeholder for compatibility)"""
        pass  # Not needed in simplified version
    
    def clear_all_states(self) -> None:
        """Clear all checked states and partial states"""
        self._checked_states.clear()
        self._partial_states.clear()
    
    def check_folder_recursively(self, folder_path: str) -> None:
        """Check all files in a folder recursively - simplified version"""
        folder_path_obj = Path(folder_path)
        if not (folder_path_obj.exists() and folder_path_obj.is_dir()):
            return
        
        # Block signals for performance during batch update
        self.blockSignals(True)
        
        try:
            # Remove from partial states and check the folder
            self._partial_states.discard(folder_path)
            self._checked_states[folder_path] = Qt.Checked
            
            # Check all children using pathlib
            for item_path in folder_path_obj.rglob('*'):
                item_str = str(item_path)
                self._partial_states.discard(item_str)
                self._checked_states[item_str] = Qt.Checked
        
        finally:
            self.blockSignals(False)
        
        # Emit signal for the folder to refresh the view
        folder_index = self.index(folder_path)
        if folder_index.isValid():
            self.dataChanged.emit(folder_index, folder_index, [Qt.CheckStateRole])
            # Force refresh of the tree view
            self._emit_data_changed_for_children(folder_index)
    
    def _emit_data_changed_for_children(self, parent_index: QModelIndex) -> None:
        """Emit data changed signal for all visible children to refresh checkboxes"""
        for row in range(self.rowCount(parent_index)):
            child_index = self.index(row, 0, parent_index)
            if child_index.isValid():
                self.dataChanged.emit(child_index, child_index, [Qt.CheckStateRole])
                if self.isDir(child_index):
                    self._emit_data_changed_for_children(child_index)


class FileSelector(QWidget):
    """
    File selector with QTreeView and checkbox functionality for hierarchical display
    """
    
    # Signals
    selection_changed = pyqtSignal(list)  # Emitted when file selection changes
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.file_model = FileSelectionModel()
        self.current_root_indices = []  # Track added root indices
        
        self._setup_ui()
        self._connect_signals()
    
    def _setup_ui(self) -> None:
        """Set up the user interface with QTreeView and controls"""
        layout = QVBoxLayout(self)
        
        # Title and controls section
        controls_group = QGroupBox("File Selection")
        controls_layout = QVBoxLayout(controls_group)
        
        # Buttons for adding files/folders
        button_layout = QHBoxLayout()
        
        self.add_files_btn = QPushButton("Add Files...")
        self.add_folder_btn = QPushButton("Add Folder...")
        self.clear_all_btn = QPushButton("Clear All")
        self.expand_all_btn = QPushButton("Expand All")
        self.collapse_all_btn = QPushButton("Collapse All")
        
        button_layout.addWidget(self.add_files_btn)
        button_layout.addWidget(self.add_folder_btn)
        button_layout.addWidget(self.clear_all_btn)
        button_layout.addStretch()
        button_layout.addWidget(self.expand_all_btn)
        button_layout.addWidget(self.collapse_all_btn)
        
        controls_layout.addLayout(button_layout)
        
        # TreeView for hierarchical file display
        self.tree_view = QTreeView()
        self.tree_view.setModel(None)  # Start with no model to show empty state
        self.tree_view.setHeaderHidden(False)
        self.tree_view.setRootIsDecorated(True)
        self.tree_view.setAlternatingRowColors(True)
        self.tree_view.setSortingEnabled(True)
        
        # Configure tree view (will be applied when model is set)
        header = self.tree_view.header()
        
        # Show placeholder text when empty
        self.tree_view.setStyleSheet("""
            QTreeView {
                background-color: #f8f9fa;
                border: 2px dashed #dee2e6;
                color: #6c757d;
            }
            QTreeView::item {
                padding: 5px;
            }
        """)
        
        # Add empty state label that overlays the tree view
        self.empty_state_label = QLabel("No files or folders selected.\nClick 'Add Files...' or 'Add Folder...' to get started.")
        self.empty_state_label.setAlignment(Qt.AlignCenter)
        self.empty_state_label.setStyleSheet("""
            QLabel {
                color: #6c757d;
                font-size: 14px;
                font-style: italic;
                background: transparent;
            }
        """)
        
        # Create a stacked layout to show empty state or tree view
        tree_container = QWidget()
        tree_layout = QVBoxLayout(tree_container)
        tree_layout.setContentsMargins(0, 0, 0, 0)
        tree_layout.addWidget(self.tree_view)
        tree_layout.addWidget(self.empty_state_label)
        
        # Position empty label on top of tree view
        self.empty_state_label.raise_()
        
        controls_layout.addWidget(tree_container)
        
        # Selection summary
        self.selection_summary = QLabel("No files selected. Add files or folders to get started.")
        self.selection_summary.setStyleSheet("color: gray; font-style: italic; padding: 5px;")
        controls_layout.addWidget(self.selection_summary)
        
        layout.addWidget(controls_group)
    
    def _connect_signals(self) -> None:
        """Connect widget signals"""
        self.add_files_btn.clicked.connect(self._add_files)
        self.add_folder_btn.clicked.connect(self._add_folder)
        self.clear_all_btn.clicked.connect(self._clear_all)
        self.expand_all_btn.clicked.connect(self.tree_view.expandAll)
        self.collapse_all_btn.clicked.connect(self.tree_view.collapseAll)
        
        # Connect model signals
        self.file_model.dataChanged.connect(self._on_model_data_changed)
        
        # Also connect tree view click events for immediate feedback
        self.tree_view.clicked.connect(self._on_tree_item_clicked)
    
    def _add_files(self) -> None:
        """Open file dialog to add multiple files"""
        file_dialog = QFileDialog()
        file_dialog.setFileMode(QFileDialog.ExistingFiles)
        file_dialog.setNameFilter("Log files (*.log *.txt);;All files (*.*)")
        
        if file_dialog.exec_():
            selected_files = file_dialog.selectedFiles()
            if selected_files:
                self._add_files_to_model(selected_files)
    
    def _add_folder(self) -> None:
        """Open folder dialog to add a directory"""
        folder_path = QFileDialog.getExistingDirectory(
            self, 
            "Select Folder", 
            "", 
            QFileDialog.ShowDirsOnly
        )
        
        if folder_path:
            self._add_folder_to_model(folder_path)
    
    def _add_files_to_model(self, file_paths: List[str]) -> None:
        """Add individual files to the model with dynamic TreeView root update"""
        # Set up the model if this is the first addition
        if self.tree_view.model() is None:
            self._setup_tree_model()
        
        if not file_paths:
            return
        
        # Mark selected files as checked
        for file_path in file_paths:
            normalized_path = str(Path(file_path).resolve())
            self.file_model._checked_states[normalized_path] = Qt.Checked
            # Also ensure no partial state
            self.file_model._partial_states.discard(normalized_path)
        
        # Dynamic TreeView root calculation based on specification
        self._update_treeview_root_dynamically(file_paths)
        
        self._hide_empty_state()
        self._update_selection_summary()
    
    def _update_treeview_root_dynamically(self, new_file_paths: List[str]) -> None:
        """Update TreeView root dynamically based on file paths per specification"""
        # Get all currently selected files
        all_selected_files = self.get_selected_files()
        all_selected_files.extend(new_file_paths)
        
        if not all_selected_files:
            return
        
        # Use the improved common path finding logic
        self._calculate_and_set_optimal_root(all_selected_files)
        
        # Uncheck non-selected files if we have a single parent directory
        path_objects = [Path(fp).resolve() for fp in all_selected_files]
        parent_dirs = [p.parent for p in path_objects]
        unique_parents = set(parent_dirs)
        
        if len(unique_parents) == 1:
            # Single directory case: uncheck non-selected files in the directory
            self._uncheck_non_selected_files_in_directory(parent_dirs[0], all_selected_files)
    
    def _uncheck_non_selected_files_in_directory(self, directory: Path, selected_files: List[str]) -> None:
        """Uncheck files in directory that weren't explicitly selected"""
        selected_paths = {str(Path(fp).resolve()) for fp in selected_files}
        
        try:
            # First, ensure the directory itself is unchecked
            dir_path = str(directory.resolve())
            if dir_path not in selected_paths:
                self.file_model._checked_states[dir_path] = Qt.Unchecked
                self.file_model._partial_states.discard(dir_path)
            
            # Uncheck non-selected files and subdirectories
            for item in directory.iterdir():
                item_path = str(item.resolve())
                
                if item_path not in selected_paths:
                    self.file_model._checked_states[item_path] = Qt.Unchecked
                    self.file_model._partial_states.discard(item_path)
                    
                    # If it's a directory, recursively uncheck its contents
                    if item.is_dir():
                        self._uncheck_directory_recursively(item)
        
        except (PermissionError, OSError):
            pass  # Skip inaccessible directories
    
    def _uncheck_directory_recursively(self, directory: Path) -> None:
        """Recursively uncheck all files in a directory"""
        try:
            for item in directory.rglob('*'):
                item_path = str(item.resolve())
                self.file_model._checked_states[item_path] = Qt.Unchecked
                self.file_model._partial_states.discard(item_path)
        except (PermissionError, OSError):
            pass
    
    def _add_folder_to_model(self, folder_path: str) -> None:
        """Add a folder to the model with dynamic root update"""
        # Set up the model if this is the first addition
        if self.tree_view.model() is None:
            self._setup_tree_model()
        
        # Get all currently selected paths including this new folder
        current_selected = self.get_selected_files()
        all_paths = current_selected + [folder_path]
        
        # Calculate optimal root for TreeView
        self._calculate_and_set_optimal_root(all_paths)
        
        # Auto-select all files in the added folder (with slight delay to ensure model is ready)
        QTimer.singleShot(100, lambda: self.file_model.check_folder_recursively(folder_path))
        
        self._hide_empty_state()
        self._update_selection_summary()
    
    def _calculate_and_set_optimal_root(self, all_paths: List[str]) -> None:
        """Calculate and set optimal TreeView root based on all selected paths"""
        if not all_paths:
            return
        
        # Find common root directory
        path_objects = [Path(p).resolve() for p in all_paths]
        
        if len(path_objects) == 1:
            # Single item - show its parent or itself if it's a directory
            path = path_objects[0]
            if path.is_dir():
                root_path = str(path)
            else:
                root_path = str(path.parent)
        else:
            # Multiple items - find the actual common root path
            common_root = self._find_common_path(path_objects)
            root_path = str(common_root)
        
        # Set the calculated root
        new_root_index = self.file_model.index(root_path)
        
        # Check if we need to update the root
        if not self.current_root_indices or self.file_model.filePath(self.current_root_indices[0]) != root_path:
            self.tree_view.setRootIndex(new_root_index)
            self.current_root_indices = [new_root_index]
    
    def _find_common_path(self, paths: List[Path]) -> Path:
        """Find the deepest common path among multiple paths"""
        if not paths:
            return Path("")
        
        if len(paths) == 1:
            return paths[0] if paths[0].is_dir() else paths[0].parent
        
        # Start with the first path and find common parts with others
        common_parts = list(paths[0].parts)
        
        for path in paths[1:]:
            path_parts = list(path.parts)
            
            # Find common parts from the beginning
            new_common = []
            for i, (part1, part2) in enumerate(zip(common_parts, path_parts)):
                if part1 == part2:
                    new_common.append(part1)
                else:
                    break
            
            common_parts = new_common
            
            # If no common parts left, use root
            if not common_parts:
                return Path("/") if str(paths[0]).startswith("/") else Path(paths[0].parts[0])
        
        # Reconstruct path from common parts
        if not common_parts:
            # Fallback to drive root or filesystem root
            return Path("/") if str(paths[0]).startswith("/") else Path(paths[0].parts[0])
        
        try:
            common_path = Path(*common_parts)
            # Ensure the path exists and is a directory
            if common_path.exists() and common_path.is_dir():
                return common_path
            else:
                # Go up to parent directory
                return common_path.parent if common_path.parent.exists() else Path("/")
        except (ValueError, OSError):
            # Fallback to filesystem root
            return Path("/") if str(paths[0]).startswith("/") else Path(paths[0].parts[0])
    
    def _setup_tree_model(self) -> None:
        """Set up the tree view model and configure columns"""
        self.tree_view.setModel(self.file_model)
        
        # Configure tree view columns
        header = self.tree_view.header()
        header.setSectionResizeMode(0, QHeaderView.Stretch)  # Name column
        header.hideSection(1)  # Hide size column initially
        header.hideSection(2)  # Hide type column initially  
        header.hideSection(3)  # Hide date modified column initially
    
    def _hide_empty_state(self) -> None:
        """Hide the empty state label"""
        self.empty_state_label.hide()
    
    def _show_empty_state(self) -> None:
        """Show the empty state label"""
        self.empty_state_label.show()
    
    def _clear_all(self) -> None:
        """Clear all files and folders with full state reset"""
        # Clear all checked states and partial states
        self.file_model.clear_all_states()
        
        # Reset root indices tracking
        self.current_root_indices.clear()
        
        # Reset tree view to no model
        self.tree_view.setModel(None)
        
        # Show empty state
        self._show_empty_state()
        
        # Update UI
        self._update_selection_summary()
        self._emit_selection_changed()
    
    def _on_model_data_changed(self, top_left: QModelIndex, bottom_right: QModelIndex, roles: List[int]) -> None:
        """Handle model data changes (checkbox state changes)"""
        # Force a complete refresh of the tree view to show updated checkbox states
        if self.tree_view.model():
            # Update the entire visible area
            self.tree_view.viewport().update()
        
        # Update selection summary and emit changes
        self._update_selection_summary()
        self._emit_selection_changed()
    
    def _on_tree_item_clicked(self, index: QModelIndex) -> None:
        """Handle tree view item clicks - provides immediate feedback"""
        # Force a complete UI refresh after any click
        QTimer.singleShot(10, lambda: self.tree_view.viewport().update())
        QTimer.singleShot(50, self._update_selection_summary)  # Small delay to ensure state is updated
        QTimer.singleShot(50, self._emit_selection_changed)
    
    def _update_selection_summary(self) -> None:
        """Update the selection summary label - only show file counts"""
        total_files = self.get_total_files_count()
        
        if total_files == 0:
            self.selection_summary.setText("No files selected. Add files or folders to get started.")
        else:
            self.selection_summary.setText(f"{total_files} file{'s' if total_files != 1 else ''} selected for masking.")
    
    def _emit_selection_changed(self) -> None:
        """Emit selection changed signal with current file list"""
        selected_files = self.get_selected_files()
        self.selection_changed.emit(selected_files)
    
    def get_selected_files(self) -> List[str]:
        """Get list of all files that will be processed (including files in selected directories)"""
        return self.file_model.get_all_files_from_checked_items()
    
    def get_directly_selected_files(self) -> List[str]:
        """Get list of directly selected files only (not files in directories)"""
        selected_files = []
        
        # Get directly checked files from the model
        for path, state in self.file_model._checked_states.items():
            if state == Qt.Checked:
                path_obj = Path(path)
                # Only add files, not directories
                if path_obj.exists() and path_obj.is_file():
                    selected_files.append(path)
        
        return selected_files
    
    def get_selected_items(self) -> Dict[str, List[str]]:
        """Get selected items separated by type"""
        selected_files = []
        selected_directories = []
        
        # Get all checked items from the model
        for path, state in self.file_model._checked_states.items():
            if state == Qt.Checked:
                path_obj = Path(path)
                if path_obj.exists():
                    if path_obj.is_file():
                        selected_files.append(path)
                    elif path_obj.is_dir():
                        selected_directories.append(path)
        
        return {
            'files': selected_files,
            'directories': selected_directories
        }
    
    def get_total_files_count(self) -> int:
        """Get total count of files (including files in selected directories)"""
        return len(self.get_selected_files())
    
    def add_files(self, file_paths: List[str]) -> None:
        """Programmatically add files (for external use)"""
        if file_paths:
            self._add_files_to_model(file_paths)
    
    def add_folder(self, folder_path: str) -> None:
        """Programmatically add folder (for external use)"""
        if folder_path and Path(folder_path).is_dir():
            self._add_folder_to_model(folder_path)


# For testing purposes
if __name__ == "__main__":
    import sys
    from PyQt5.QtWidgets import QApplication, QMainWindow
    
    app = QApplication(sys.argv)
    
    # Create test window
    window = QMainWindow()
    file_selector = FileSelector()
    
    # Connect signal for testing
    def on_selection_changed(files):
        print(f"Selected files: {len(files)} files")
        for f in files[:5]:  # Show first 5
            print(f"  {f}")
        if len(files) > 5:
            print(f"  ... and {len(files) - 5} more files")
    
    file_selector.selection_changed.connect(on_selection_changed)
    
    window.setCentralWidget(file_selector)
    window.setWindowTitle("File Selector Test")
    window.resize(800, 600)
    window.show()
    
    sys.exit(app.exec_())