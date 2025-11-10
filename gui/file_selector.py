"""
File Selector GUI Component for Log Masking Tool

This module provides a simple file selection interface.
Simplified to avoid segmentation faults with complex TreeView models.
"""

from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                            QListWidget, QFileDialog, QLabel, QCheckBox, QMessageBox,
                            QListWidgetItem)
from PyQt5.QtCore import Qt, pyqtSignal
from pathlib import Path
from typing import List


class FileSelector(QWidget):
    """
    Simplified file selector using QListWidget instead of QTreeView to avoid segfaults
    """
    
    # Signals
    selection_changed = pyqtSignal(list)  # Emitted when file selection changes
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.selected_files = []  # List of selected file paths
        
        self._setup_ui()
        self._connect_signals()
    
    def _setup_ui(self) -> None:
        """Set up the user interface"""
        layout = QVBoxLayout(self)
        
        # Title
        title_label = QLabel("File Selection")
        title_label.setStyleSheet("font-weight: bold; font-size: 14px;")
        layout.addWidget(title_label)
        
        # Buttons for file/folder selection
        button_layout = QHBoxLayout()
        
        self.select_files_btn = QPushButton("Select Files...")
        self.select_folder_btn = QPushButton("Select Folder...")
        self.clear_selection_btn = QPushButton("Clear All")
        
        button_layout.addWidget(self.select_files_btn)
        button_layout.addWidget(self.select_folder_btn)
        button_layout.addWidget(self.clear_selection_btn)
        button_layout.addStretch()
        
        layout.addLayout(button_layout)
        
        # File list widget
        self.file_list = QListWidget()
        self.file_list.setSelectionMode(QListWidget.MultiSelection)
        layout.addWidget(self.file_list)
        
        # Status label
        self.status_label = QLabel("No files selected")
        self.status_label.setStyleSheet("color: gray; font-style: italic;")
        layout.addWidget(self.status_label)
    
    def _connect_signals(self) -> None:
        """Connect widget signals"""
        self.select_files_btn.clicked.connect(self._select_files)
        self.select_folder_btn.clicked.connect(self._select_folder)
        self.clear_selection_btn.clicked.connect(self._clear_selection)
        self.file_list.itemSelectionChanged.connect(self._on_selection_changed)
    
    def _select_files(self) -> None:
        """Open file dialog to select multiple files"""
        file_dialog = QFileDialog()
        file_dialog.setFileMode(QFileDialog.ExistingFiles)
        file_dialog.setNameFilter("Log files (*.log *.txt);;All files (*.*)")
        
        if file_dialog.exec_():
            selected_files = file_dialog.selectedFiles()
            if selected_files:
                self._add_files_to_list(selected_files)
    
    def _select_folder(self) -> None:
        """Open folder dialog to select a directory"""
        folder_path = QFileDialog.getExistingDirectory(
            self, 
            "Select Folder", 
            "", 
            QFileDialog.ShowDirsOnly
        )
        
        if folder_path:
            self._add_folder_to_list(folder_path)
    
    def _clear_selection(self) -> None:
        """Clear all selected files"""
        reply = QMessageBox.question(
            self, 
            "Clear Selection", 
            "Are you sure you want to clear all selected files?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.file_list.clear()
            self.selected_files.clear()
            self._update_status()
            self.selection_changed.emit([])
    
    def _add_files_to_list(self, file_paths: List[str]) -> None:
        """Add individual files to the list widget"""
        for file_path in file_paths:
            if file_path not in self.selected_files:
                self.selected_files.append(file_path)
                self._add_file_item(file_path)
        
        self._update_status()
        self.selection_changed.emit(self.get_selected_files())
    
    def _add_folder_to_list(self, folder_path: str) -> None:
        """Add folder and its contents to the list widget"""
        folder_path = Path(folder_path)
        
        try:
            # Find all files in the folder
            files_found = []
            for file_path in folder_path.rglob('*'):
                if file_path.is_file():
                    files_found.append(str(file_path))
            
            if files_found:
                self._add_files_to_list(files_found)
            else:
                QMessageBox.information(self, "No Files", f"No files found in {folder_path}")
                
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Error reading folder {folder_path}: {str(e)}")
    
    def _add_file_item(self, file_path: str) -> None:
        """Add a single file item to the list widget"""
        path = Path(file_path)
        
        # Create list item
        item_text = f"{path.name} ({path.parent})"
        item = QListWidgetItem(item_text)
        item.setData(Qt.UserRole, file_path)
        item.setSelected(True)  # Select by default
        
        self.file_list.addItem(item)
    
    def _on_selection_changed(self) -> None:
        """Handle selection changes in the list"""
        self._update_status()
        self.selection_changed.emit(self.get_selected_files())
    
    def _update_status(self) -> None:
        """Update the status label"""
        selected_files = self.get_selected_files()
        total_files = len(selected_files)
        
        if total_files == 0:
            self.status_label.setText("No files selected")
        elif total_files == 1:
            self.status_label.setText("1 file selected")
        else:
            self.status_label.setText(f"{total_files} files selected")
    
    def get_selected_files(self) -> List[str]:
        """Get list of currently selected files"""
        selected_files = []
        
        for i in range(self.file_list.count()):
            item = self.file_list.item(i)
            if item.isSelected():
                file_path = item.data(Qt.UserRole)
                if file_path:
                    selected_files.append(file_path)
        
        return selected_files
    
    def set_selected_files(self, file_paths: List[str]) -> None:
        """Programmatically set the selected files"""
        self._clear_selection()
        if file_paths:
            self._add_files_to_list(file_paths)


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
        print(f"Selected files: {files}")
    
    file_selector.selection_changed.connect(on_selection_changed)
    
    window.setCentralWidget(file_selector)
    window.setWindowTitle("File Selector Test")
    window.resize(800, 600)
    window.show()
    
    sys.exit(app.exec_())