"""
File Selector GUI Component for Log Masking Tool

This module provides a QTreeView-based file selection interface with checkbox functionality
for hierarchical file display and exclusion capabilities as per specification.
"""

from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                            QTreeView, QFileDialog, QLabel, QCheckBox, QMessageBox,
                            QHeaderView, QGroupBox, QSplitter, QFileSystemModel)
from PyQt5.QtCore import Qt, pyqtSignal, QModelIndex, QDir, QFileInfo, QTimer
from PyQt5.QtGui import QStandardItemModel, QStandardItem
from pathlib import Path
from typing import List, Dict, Set


class FileSelectionModel(QFileSystemModel):
    """
    Custom QFileSystemModel with checkbox functionality for file selection
    """
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._checked_states = {}  # Dict to store checked states: {file_path: bool}
        self.setRootPath("")
        self.setFilter(QDir.AllDirs | QDir.Files | QDir.NoDotAndDotDot)
        
    def data(self, index: QModelIndex, role: int = Qt.DisplayRole):
        """Override data method to provide checkbox functionality"""
        if role == Qt.CheckStateRole and index.column() == 0:
            file_path = self.filePath(index)
            return Qt.Checked if self._checked_states.get(file_path, False) else Qt.Unchecked
        
        return super().data(index, role)
    
    def setData(self, index: QModelIndex, value, role: int = Qt.EditRole) -> bool:
        """Override setData to handle checkbox state changes"""
        if role == Qt.CheckStateRole and index.column() == 0:
            file_path = self.filePath(index)
            checked = (value == Qt.Checked)
            
            # Store state
            self._checked_states[file_path] = checked
            
            # If it's a directory, recursively update children
            if self.isDir(index):
                self._update_children_check_state(index, checked)
            
            # Update parent directories if needed
            self._update_parent_check_state(index)
            
            # Emit signal to notify views
            self.dataChanged.emit(index, index, [Qt.CheckStateRole])
            return True
        
        return super().setData(index, value, role)
    
    def flags(self, index: QModelIndex) -> Qt.ItemFlags:
        """Override flags to make items checkable"""
        default_flags = super().flags(index)
        if index.column() == 0:
            return default_flags | Qt.ItemIsUserCheckable
        return default_flags
    
    def _update_children_check_state(self, parent_index: QModelIndex, checked: bool) -> None:
        """Recursively update check state of all children"""
        for row in range(self.rowCount(parent_index)):
            child_index = self.index(row, 0, parent_index)
            child_path = self.filePath(child_index)
            
            # Update state
            self._checked_states[child_path] = checked
            
            # Recurse for directories
            if self.isDir(child_index):
                self._update_children_check_state(child_index, checked)
    
    def _update_parent_check_state(self, child_index: QModelIndex) -> None:
        """Update parent directory check state based on children"""
        parent_index = self.parent(child_index)
        if not parent_index.isValid():
            return
        
        parent_path = self.filePath(parent_index)
        
        # Count checked children
        checked_children = 0
        for row in range(self.rowCount(parent_index)):
            child_idx = self.index(row, 0, parent_index)
            child_path = self.filePath(child_idx)
            if self._checked_states.get(child_path, False):
                checked_children += 1
        
        # Set parent state
        self._checked_states[parent_path] = checked_children > 0
    
    def get_checked_files(self) -> List[str]:
        """Get list of checked file paths (files only, not directories)"""
        checked_files = []
        
        # Simply return files that are explicitly marked as True
        for path, is_checked in self._checked_states.items():
            if is_checked:
                path_obj = Path(path)
                if path_obj.exists() and path_obj.is_file():
                    checked_files.append(path)
        
        return checked_files
    
    def add_root_path(self, path: str) -> None:
        """Add a root path (placeholder for compatibility)"""
        pass  # Not needed in simplified version
    
    def clear_all_states(self) -> None:
        """Clear all checked states"""
        self._checked_states.clear()
    
    def check_folder_recursively(self, folder_path: str) -> None:
        """Check all files in a folder recursively"""
        from pathlib import Path
        
        # Use pathlib to recursively check all files
        folder_path_obj = Path(folder_path)
        if folder_path_obj.exists() and folder_path_obj.is_dir():
            # Check the folder itself
            self._checked_states[folder_path] = True
            
            # Recursively check all files and subdirectories
            for item in folder_path_obj.rglob('*'):
                self._checked_states[str(item)] = True
            
            # Emit signal for the folder to refresh the view
            folder_index = self.index(folder_path)
            if folder_index.isValid():
                self.dataChanged.emit(folder_index, folder_index, [Qt.CheckStateRole])
                # Also emit for any visible children
                self._emit_data_changed_for_children(folder_index)
    
    def _emit_data_changed_for_children(self, parent_index: QModelIndex) -> None:
        """Emit data changed signal for all children to refresh checkboxes"""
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
        """Add individual files to the model"""
        # Set up the model if this is the first addition
        if self.tree_view.model() is None:
            self._setup_tree_model()
        
        # For individual files, we need different handling than folders
        for file_path in file_paths:
            self.file_model.add_root_path(file_path)
            
            # Explicitly set this specific file as checked
            # and ensure other files in the same directory are unchecked by default
            normalized_path = str(Path(file_path).resolve())
            self.file_model._checked_states[normalized_path] = True
        
        # Display strategy: show the common parent directory but only check selected files
        if file_paths:
            # Find common parent directory for display
            parent_dirs = [Path(fp).parent for fp in file_paths]
            if len(set(parent_dirs)) == 1:
                # All files from same directory - show that directory
                parent_dir = parent_dirs[0]
                root_index = self.file_model.index(str(parent_dir))
                
                # Set the directory as root for display
                if not self.current_root_indices:
                    self.tree_view.setRootIndex(root_index)
                self.current_root_indices.append(root_index)
                
                # Important: Uncheck all other items (files and directories) that weren't selected
                try:
                    selected_paths = {str(Path(fp).resolve()) for fp in file_paths}
                    
                    # First, uncheck the parent directory itself 
                    parent_path_str = str(parent_dir.resolve())
                    self.file_model._checked_states[parent_path_str] = False
                    self.file_model._checked_states[str(parent_dir)] = False
                    
                    # Then uncheck all child items that weren't explicitly selected
                    for item in parent_dir.iterdir():
                        item_path = str(item.resolve())
                        item_path_original = str(item)
                        
                        if item_path not in selected_paths:
                            # This item was not selected - uncheck it
                            self.file_model._checked_states[item_path] = False
                            self.file_model._checked_states[item_path_original] = False
                            
                            # If it's a directory, also uncheck its children
                            if item.is_dir():
                                try:
                                    for child in item.rglob('*'):
                                        child_path = str(child.resolve())
                                        child_path_original = str(child)
                                        self.file_model._checked_states[child_path] = False  
                                        self.file_model._checked_states[child_path_original] = False
                                except (PermissionError, OSError):
                                    pass
                except (PermissionError, OSError):
                    pass
            else:
                # Files from different directories - show filesystem root
                self.tree_view.setRootIndex(self.file_model.index(""))
        
        self._hide_empty_state()
        self._update_selection_summary()
    
    def _add_folder_to_model(self, folder_path: str) -> None:
        """Add a folder to the model"""
        # Set up the model if this is the first addition
        if self.tree_view.model() is None:
            self._setup_tree_model()
        
        self.file_model.add_root_path(folder_path)
        
        # Set tree view root to show the folder
        root_index = self.file_model.index(folder_path)
        
        if not self.current_root_indices:
            # First folder added - set as root
            self.tree_view.setRootIndex(root_index)
        else:
            # Multiple roots - show from file system root
            self.tree_view.setRootIndex(QModelIndex())
        
        self.current_root_indices.append(root_index)
        
        # Auto-select all files in the added folder (with slight delay to ensure model is ready)
        QTimer.singleShot(100, lambda: self.file_model.check_folder_recursively(folder_path))
        
        self._hide_empty_state()
        self._update_selection_summary()
    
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
        """Clear all files and folders"""
        self.file_model.clear_all_states()
        self.current_root_indices.clear()
        self.tree_view.setModel(None)
        self._show_empty_state()
        self._update_selection_summary()
    
    def _on_model_data_changed(self, top_left: QModelIndex, bottom_right: QModelIndex, roles: List[int]) -> None:
        """Handle model data changes (checkbox state changes)"""
        # Always update when any model data changes - this ensures UI stays in sync
        self._update_selection_summary()
        self._emit_selection_changed()
    
    def _on_tree_item_clicked(self, index: QModelIndex) -> None:
        """Handle tree view item clicks - provides immediate feedback"""
        # Force update selection summary after any click
        QTimer.singleShot(50, self._update_selection_summary)  # Small delay to ensure state is updated
        QTimer.singleShot(50, self._emit_selection_changed)
    
    def _update_selection_summary(self) -> None:
        """Update the selection summary label"""
        checked_files = self.get_selected_files()
        total_files = len(checked_files)
        
        if total_files == 0:
            self.selection_summary.setText("No files selected. Add files or folders to get started.")
        else:
            self.selection_summary.setText(f"{total_files} files selected for masking.")
    
    def _emit_selection_changed(self) -> None:
        """Emit selection changed signal with current file list"""
        selected_files = self.get_selected_files()
        self.selection_changed.emit(selected_files)
    
    def get_selected_files(self) -> List[str]:
        """Get list of currently selected (checked) files"""
        return self.file_model.get_checked_files()
    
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