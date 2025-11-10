"""
File Conflict Dialog for Log Masking GUI Tool

This module provides a dialog for handling file conflicts when output files already exist.
"""

from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                           QPushButton, QListWidget, QButtonGroup, 
                           QRadioButton, QDialogButtonBox, QTextEdit)
from PyQt5.QtCore import Qt
from typing import List, Optional


class FileConflictDialog(QDialog):
    """
    Dialog for handling file conflicts with multiple resolution options
    """
    
    # Resolution options
    OVERWRITE_ALL = "overwrite_all"
    SKIP_ALL = "skip_all"
    CANCEL = "cancel"
    
    def __init__(self, conflict_files: List[str], parent=None):
        """
        Initialize the conflict resolution dialog
        
        Args:
            conflict_files: List of file paths that have conflicts
            parent: Parent widget
        """
        super().__init__(parent)
        
        self.conflict_files = conflict_files
        self.resolution = None
        
        self.setWindowTitle("File Conflicts Detected")
        self.setModal(True)
        self.resize(600, 400)
        
        self._setup_ui()
        
    def _setup_ui(self):
        """
        Setup the dialog user interface
        """
        layout = QVBoxLayout(self)
        
        # Title and description
        title_label = QLabel(f"Found {len(self.conflict_files)} file conflicts")
        title_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #d32f2f;")
        layout.addWidget(title_label)
        
        description = QLabel(
            "The following output files already exist. "
            "Choose how to handle these conflicts:"
        )
        description.setWordWrap(True)
        layout.addWidget(description)
        
        # File list
        files_label = QLabel("Conflicting files:")
        files_label.setStyleSheet("font-weight: bold; margin-top: 10px;")
        layout.addWidget(files_label)
        
        # Use QTextEdit for better display of long paths
        file_list = QTextEdit()
        file_list.setReadOnly(True)
        file_list.setMaximumHeight(150)
        file_text = "\n".join([f"• {file}" for file in self.conflict_files])
        file_list.setPlainText(file_text)
        layout.addWidget(file_list)
        
        # Resolution options
        options_label = QLabel("Resolution options:")
        options_label.setStyleSheet("font-weight: bold; margin-top: 15px;")
        layout.addWidget(options_label)
        
        self.button_group = QButtonGroup()
        
        # Overwrite all option
        self.overwrite_radio = QRadioButton("Overwrite all existing files")
        self.overwrite_radio.setToolTip(
            "Replace all existing files with the newly processed versions"
        )
        self.button_group.addButton(self.overwrite_radio)
        layout.addWidget(self.overwrite_radio)
        
        # Skip all option
        self.skip_radio = QRadioButton("Skip all existing files")
        self.skip_radio.setToolTip(
            "Keep existing files and skip processing for conflicting outputs"
        )
        self.skip_radio.setChecked(True)  # Default to safer option
        self.button_group.addButton(self.skip_radio)
        layout.addWidget(self.skip_radio)
        
        # Warning text
        warning_text = QLabel(
            "⚠️ Note: Choosing 'Overwrite' will permanently replace the existing files. "
            "Make sure you have backups if needed."
        )
        warning_text.setWordWrap(True)
        warning_text.setStyleSheet("color: #f57c00; margin: 10px 0;")
        layout.addWidget(warning_text)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        self.ok_button = QPushButton("Continue")
        self.ok_button.setDefault(True)
        self.ok_button.clicked.connect(self._on_ok_clicked)
        
        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.clicked.connect(self.reject)
        
        button_layout.addStretch()
        button_layout.addWidget(self.cancel_button)
        button_layout.addWidget(self.ok_button)
        
        layout.addLayout(button_layout)
        
        # Set focus to OK button
        self.ok_button.setFocus()
    
    def _on_ok_clicked(self):
        """
        Handle OK button click
        """
        if self.overwrite_radio.isChecked():
            self.resolution = self.OVERWRITE_ALL
        elif self.skip_radio.isChecked():
            self.resolution = self.SKIP_ALL
        else:
            # Should not happen, but default to skip for safety
            self.resolution = self.SKIP_ALL
        
        self.accept()
    
    def get_resolution(self) -> Optional[str]:
        """
        Get the user's resolution choice
        
        Returns:
            str: Resolution choice (OVERWRITE_ALL, SKIP_ALL, or CANCEL)
        """
        return self.resolution
    
    @staticmethod
    def show_conflict_dialog(conflict_files: List[str], parent=None) -> Optional[str]:
        """
        Show the conflict dialog and return the user's choice
        
        Args:
            conflict_files: List of conflicting file paths
            parent: Parent widget
            
        Returns:
            str: User's resolution choice or None if canceled
        """
        if not conflict_files:
            return None
        
        dialog = FileConflictDialog(conflict_files, parent)
        
        if dialog.exec_() == QDialog.Accepted:
            return dialog.get_resolution()
        else:
            return FileConflictDialog.CANCEL


# Simple confirmation dialog for single file conflicts
class SingleFileConflictDialog(QDialog):
    """
    Simple dialog for handling individual file conflicts
    """
    
    def __init__(self, file_path: str, parent=None):
        """
        Initialize dialog for single file conflict
        
        Args:
            file_path: Path to the conflicting file
            parent: Parent widget
        """
        super().__init__(parent)
        
        self.file_path = file_path
        self.overwrite = False
        
        self.setWindowTitle("File Conflict")
        self.setModal(True)
        
        self._setup_ui()
    
    def _setup_ui(self):
        """
        Setup the dialog UI
        """
        layout = QVBoxLayout(self)
        
        # Message
        message = QLabel(f"The file already exists:\n{self.file_path}")
        message.setWordWrap(True)
        layout.addWidget(message)
        
        # Question
        question = QLabel("Do you want to overwrite it?")
        question.setStyleSheet("font-weight: bold; margin: 10px 0;")
        layout.addWidget(question)
        
        # Buttons
        button_box = QDialogButtonBox(
            QDialogButtonBox.Yes | QDialogButtonBox.No,
            Qt.Horizontal
        )
        
        button_box.button(QDialogButtonBox.Yes).setText("Overwrite")
        button_box.button(QDialogButtonBox.No).setText("Skip")
        button_box.button(QDialogButtonBox.No).setDefault(True)
        
        button_box.accepted.connect(self._on_overwrite)
        button_box.rejected.connect(self.reject)
        
        layout.addWidget(button_box)
    
    def _on_overwrite(self):
        """
        Handle overwrite choice
        """
        self.overwrite = True
        self.accept()
    
    def should_overwrite(self) -> bool:
        """
        Check if user chose to overwrite
        
        Returns:
            bool: True if user chose to overwrite
        """
        return self.overwrite