#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Preview Window for Masking Results

Separate window to select files and compare masking before/after results
with line numbers and highlighting
"""

import os
from pathlib import Path
from typing import List, Dict, Optional, Tuple

from PyQt5.QtCore import Qt, pyqtSignal, QThread, pyqtSlot
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QSplitter, QTextEdit, QFileDialog, QMessageBox,
    QProgressBar, QFrame, QWidget, QGroupBox
)
from PyQt5.QtGui import QFont, QTextCharFormat, QColor, QTextCursor

import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from logic.masking_logic import MaskingLogic
from config.config_manager import ConfigManager
from gui.diff_view_widget import DiffTextEdit


class PreviewWorker(QThread):
    """Worker thread for processing preview"""
    preview_ready = pyqtSignal(str, str)  # original_text, masked_text
    error_occurred = pyqtSignal(str)
    
    def __init__(self, file_path: str, config_manager: ConfigManager):
        super().__init__()
        self.file_path = file_path
        self.config_manager = config_manager
        
    def run(self):
        try:
            # Read file content
            with open(self.file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            
            # Create masking logic
            top_module = self.config_manager.get_top_module_name()
            rules = self.config_manager.get_rules()
            
            if not top_module:
                self.error_occurred.emit("Top Module Name is not configured.")
                return
                
            masking_logic = MaskingLogic(top_module, rules)
            
            # Generate preview (process entire file)
            lines = content.split('\n')
            original_lines = []
            masked_lines = []
            
            for line in lines:
                original_lines.append(line)
                masked_line = masking_logic.process_line(line)
                masked_lines.append(masked_line)
            
            original_text = '\n'.join(original_lines)
            masked_text = '\n'.join(masked_lines)
            
            self.preview_ready.emit(original_text, masked_text)
            
        except Exception as e:
            self.error_occurred.emit(f"Error generating preview: {str(e)}")


class FileComparisonWidget(QWidget):
    """File content side-by-side comparison widget"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        
    def setup_ui(self):
        layout = QVBoxLayout(self)
        
        # Create diff view section  
        diff_group = QGroupBox("Before / After Comparison")
        diff_layout = QVBoxLayout(diff_group)
        
        # Create splitter for side-by-side view
        self.diff_splitter = QSplitter(Qt.Horizontal)
        
        # Left side: Original text
        left_frame = QFrame()
        left_layout = QVBoxLayout(left_frame)
        left_layout.setContentsMargins(5, 5, 5, 5)
        
        original_label = QLabel("Original")
        original_label.setFont(QFont("Arial", 10, QFont.Bold))
        original_label.setStyleSheet("color: #dc3545; padding: 4px;")  # Red
        left_layout.addWidget(original_label)
        
        self.original_text = DiffTextEdit()
        self.original_text.setReadOnly(True)
        left_layout.addWidget(self.original_text)
        
        # Right side: Masked text
        right_frame = QFrame()
        right_layout = QVBoxLayout(right_frame)
        right_layout.setContentsMargins(5, 5, 5, 5)
        
        masked_label = QLabel("Masked")
        masked_label.setFont(QFont("Arial", 10, QFont.Bold))
        masked_label.setStyleSheet("color: #28a745; padding: 4px;")  # Green
        right_layout.addWidget(masked_label)
        
        self.masked_text = DiffTextEdit()
        self.masked_text.setReadOnly(True)
        right_layout.addWidget(self.masked_text)
        
        self.diff_splitter.addWidget(left_frame)
        self.diff_splitter.addWidget(right_frame)
        self.diff_splitter.setSizes([500, 500])  # Equal width
        
        diff_layout.addWidget(self.diff_splitter)
        layout.addWidget(diff_group)
        
        # Setup scroll synchronization
        self.setup_scroll_sync()
        
    def setup_scroll_sync(self):
        """Synchronize scrolling between left and right panels"""
        # Vertical scrollbar synchronization
        original_scrollbar = self.original_text.verticalScrollBar()
        masked_scrollbar = self.masked_text.verticalScrollBar()
        
        original_scrollbar.valueChanged.connect(
            lambda value: masked_scrollbar.setValue(value) if masked_scrollbar.value() != value else None
        )
        masked_scrollbar.valueChanged.connect(
            lambda value: original_scrollbar.setValue(value) if original_scrollbar.value() != value else None
        )
        
        # Horizontal scrollbar synchronization
        original_h_scrollbar = self.original_text.horizontalScrollBar()
        masked_h_scrollbar = self.masked_text.horizontalScrollBar()
        
        original_h_scrollbar.valueChanged.connect(
            lambda value: masked_h_scrollbar.setValue(value) if masked_h_scrollbar.value() != value else None
        )
        masked_h_scrollbar.valueChanged.connect(
            lambda value: original_h_scrollbar.setValue(value) if original_h_scrollbar.value() != value else None
        )
    
    def set_content(self, original_text: str, masked_text: str):
        """Set text content for comparison"""
        original_lines = original_text.split('\n')
        masked_lines = masked_text.split('\n')
        
        # Generate line types for highlighting
        original_line_types = []
        masked_line_types = []
        
        for orig, masked in zip(original_lines, masked_lines):
            if orig != masked:
                original_line_types.append('removed')
                masked_line_types.append('added')
            else:
                original_line_types.append('normal')
                masked_line_types.append('normal')
        
        # Set content with diff highlighting
        self.original_text.set_diff_content(original_lines, original_line_types)
        self.masked_text.set_diff_content(masked_lines, masked_line_types)
    
    def clear_content(self):
        """Clear content"""
        self.original_text.clear()
        self.masked_text.clear()


class PreviewWindow(QDialog):
    """Masking preview separate window"""
    
    def __init__(self, config_manager: ConfigManager, selected_files: List[str] = None, parent=None):
        super().__init__(parent)
        self.config_manager = config_manager
        self.selected_files = selected_files or []
        self.preview_worker = None
        
        self.setup_ui()
        self.setup_connections()
        self.populate_file_list()
        
    def setup_ui(self):
        """Setup UI components"""
        self.setWindowTitle("Masking Preview")
        self.setMinimumSize(1000, 600)
        self.resize(1200, 800)
        
        layout = QVBoxLayout(self)
        
        # File selection area
        file_selection_layout = QHBoxLayout()
        
        file_selection_layout.addWidget(QLabel("Select File:"))
        
        self.file_combo = QComboBox()
        self.file_combo.setMinimumWidth(400)
        file_selection_layout.addWidget(self.file_combo)
        
        self.browse_btn = QPushButton("Browse...")
        file_selection_layout.addWidget(self.browse_btn)
        
        self.preview_btn = QPushButton("Update Preview")
        self.preview_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                padding: 8px 16px;
                font-weight: bold;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """)
        file_selection_layout.addWidget(self.preview_btn)
        
        file_selection_layout.addStretch()
        
        layout.addLayout(file_selection_layout)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
        
        # Comparison widget
        self.comparison_widget = FileComparisonWidget()
        layout.addWidget(self.comparison_widget)
        
        # Bottom buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        self.close_btn = QPushButton("Close")
        button_layout.addWidget(self.close_btn)
        
        layout.addLayout(button_layout)
        
    def setup_connections(self):
        """Connect signals"""
        self.browse_btn.clicked.connect(self.browse_file)
        self.preview_btn.clicked.connect(self.update_preview)
        self.close_btn.clicked.connect(self.close)
        
    def populate_file_list(self):
        """Populate file list"""
        self.file_combo.clear()
        
        if not self.selected_files:
            self.file_combo.addItem("Please select a file", "")
            self.preview_btn.setEnabled(False)
            return
            
        for file_path in self.selected_files:
            # Display as relative path
            if os.path.exists(file_path):
                display_name = os.path.relpath(file_path)
                self.file_combo.addItem(display_name, file_path)
        
        self.preview_btn.setEnabled(self.file_combo.count() > 0)
        
    def browse_file(self):
        """Browse for file"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select File for Preview",
            "",
            "All Files (*)"
        )
        
        if file_path:
            display_name = os.path.relpath(file_path)
            # Add if not already in list
            existing_paths = [self.file_combo.itemData(i) for i in range(self.file_combo.count())]
            if file_path not in existing_paths:
                self.file_combo.addItem(display_name, file_path)
                self.file_combo.setCurrentIndex(self.file_combo.count() - 1)
                
            self.preview_btn.setEnabled(True)
    
    def update_preview(self):
        """Update preview"""
        current_file = self.file_combo.currentData()
        if not current_file or not os.path.exists(current_file):
            QMessageBox.warning(self, "Error", "Please select a valid file.")
            return
            
        # Validate Top Module Name
        top_module = self.config_manager.get_top_module_name()
        if not top_module:
            QMessageBox.warning(
                self, 
                "Configuration Error", 
                "Top Module Name is not configured.\nPlease set Top Module Name in the main window."
            )
            return
        
        # Start worker thread for preview generation
        self.start_preview_worker(current_file)
    
    def start_preview_worker(self, file_path: str):
        """Start preview worker"""
        if self.preview_worker and self.preview_worker.isRunning():
            self.preview_worker.terminate()
            self.preview_worker.wait()
        
        self.preview_worker = PreviewWorker(file_path, self.config_manager)
        self.preview_worker.preview_ready.connect(self.on_preview_ready)
        self.preview_worker.error_occurred.connect(self.on_preview_error)
        
        # Change UI state
        self.preview_btn.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)  # Indeterminate progress
        
        self.preview_worker.start()
    
    @pyqtSlot(str, str)
    def on_preview_ready(self, original_text: str, masked_text: str):
        """Preview ready callback"""
        self.comparison_widget.set_content(original_text, masked_text)
        
        # Restore UI state
        self.preview_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
    
    @pyqtSlot(str)
    def on_preview_error(self, error_message: str):
        """Preview error handler"""
        QMessageBox.critical(self, "Preview Error", error_message)
        
        # Restore UI state
        self.preview_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
    
    def closeEvent(self, event):
        """Handle window close event"""
        if self.preview_worker and self.preview_worker.isRunning():
            self.preview_worker.terminate()
            self.preview_worker.wait()
        event.accept()


if __name__ == '__main__':
    import sys
    from PyQt5.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    
    # Test configuration
    from config.config_manager import ConfigManager
    config_manager = ConfigManager()
    config_manager.set_top_module_name("hdl_top")
    
    window = PreviewWindow(config_manager, ["test_file.log"])
    window.show()
    
    sys.exit(app.exec_())