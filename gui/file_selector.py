"""
File Selector GUI Component for Log Masking Tool

This module provides a QTreeView-based file selection interface with checkbox functionality
for hierarchical file display and exclusion capabilities as per specification.
"""

from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                            QTreeView, QFileDialog, QLabel, QCheckBox, QMessageBox,
                            QHeaderView, QGroupBox, QSplitter, QFileSystemModel)
from PyQt5.QtCore import Qt, pyqtSignal, QModelIndex, QDir, QFileInfo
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
        self._root_paths = set()  # Set to store root paths
        self.setRootPath("")
        self.setFilter(QDir.AllDirs | QDir.Files | QDir.NoDotAndDotDot)
        
    def data(self, index: QModelIndex, role: int = Qt.DisplayRole):
        """Override data method to provide checkbox functionality"""
        if role == Qt.CheckStateRole and index.column() == 0:
            file_path = self.filePath(index)
            return Qt.Checked if self._checked_states.get(file_path, True) else Qt.Unchecked
        
        return super().data(index, role)
    
    def setData(self, index: QModelIndex, value, role: int = Qt.EditRole) -> bool:
        """Override setData to handle checkbox state changes"""
        if role == Qt.CheckStateRole and index.column() == 0:
            file_path = self.filePath(index)
            self._checked_states[file_path] = (value == Qt.Checked)
            
            # If it's a directory, recursively update children
            if self.isDir(index):
                self._update_children_check_state(index, value == Qt.Checked)
            
            # Update parent directories if needed
            self._update_parent_check_state(index)
            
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
            self._checked_states[child_path] = checked
            
            if self.isDir(child_index):
                self._update_children_check_state(child_index, checked)
    
    def _update_parent_check_state(self, child_index: QModelIndex) -> None:
        """Update parent directory check state based on children"""
        parent_index = self.parent(child_index)
        if not parent_index.isValid():
            return
        
        parent_path = self.filePath(parent_index)
        
        # Count checked/unchecked children
        total_children = 0
        checked_children = 0
        
        for row in range(self.rowCount(parent_index)):
            child_idx = self.index(row, 0, parent_index)
            child_path = self.filePath(child_idx)
            total_children += 1
            if self._checked_states.get(child_path, True):
                checked_children += 1
        
        # Set parent state based on children
        if checked_children == 0:
            self._checked_states[parent_path] = False
        elif checked_children == total_children:
            self._checked_states[parent_path] = True
        else:
            # Partially checked - we'll mark as checked for now
            self._checked_states[parent_path] = True
    
    def get_checked_files(self) -> List[str]:
        """Get list of checked file paths (files only, not directories)"""
        checked_files = []
        
        def collect_checked_files(path: str) -> None:
            path_obj = Path(path)
            if not path_obj.exists():
                return
                
            if path_obj.is_file():
                # File is checked if not explicitly unchecked (default is checked)
                if self._checked_states.get(path, True):
                    checked_files.append(path)
            elif path_obj.is_dir():
                # Only traverse if directory is checked
                if self._checked_states.get(path, True):
                    try:
                        for child in path_obj.iterdir():
                            collect_checked_files(str(child))
                    except (PermissionError, OSError):
                        pass  # Skip inaccessible directories
        
        # Collect files from all added root paths
        if hasattr(self, '_root_paths') and self._root_paths:
            for root_path in self._root_paths:
                collect_checked_files(root_path)
        
        return checked_files
    
    def add_root_path(self, path: str) -> None:
        """Add a root path to track"""
        if not hasattr(self, '_root_paths'):
            self._root_paths = set()
        self._root_paths.add(path)
    
    def clear_root_paths(self) -> None:
        """Clear all root paths"""
        if hasattr(self, '_root_paths'):
            self._root_paths.clear()
        self._checked_states.clear()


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
        
        for file_path in file_paths:
            self.file_model.add_root_path(file_path)
            
            # Set tree view root to show the files
            parent_dir = Path(file_path).parent
            root_index = self.file_model.index(str(parent_dir))
            
            if not self.current_root_indices:
                self.tree_view.setRootIndex(root_index)
            
            self.current_root_indices.append(root_index)
        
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
        self.file_model.clear_root_paths()
        self.current_root_indices.clear()
        self.tree_view.setModel(None)  # Remove model to show empty state
        self._show_empty_state()
        self._update_selection_summary()
    
    def _on_model_data_changed(self, top_left: QModelIndex, bottom_right: QModelIndex, roles: List[int]) -> None:
        """Handle model data changes (checkbox state changes)"""
        if Qt.CheckStateRole in roles:
            self._update_selection_summary()
            self._emit_selection_changed()
    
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