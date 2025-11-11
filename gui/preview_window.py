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

from PyQt5.QtCore import Qt, pyqtSignal, QThread, pyqtSlot, QSize
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QSplitter, QTextEdit, QFileDialog, QMessageBox,
    QProgressBar, QFrame, QWidget, QGroupBox, QApplication, QShortcut
)
from PyQt5.QtGui import (QFont, QTextCharFormat, QColor, QTextCursor, 
                        QPainter, QFontMetrics, QKeySequence)

import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from logic.masking_logic import MaskingLogic
from config.config_manager import ConfigManager


class FixedHeightComboBox(QComboBox):
    """Custom QComboBox with fixed dropdown height"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.max_visible_items = 10
        
    def showPopup(self):
        """Override showPopup to control dropdown size"""
        # Calculate item height
        font_metrics = self.fontMetrics()
        item_height = font_metrics.height() + 8  # Add padding
        max_height = item_height * self.max_visible_items + 4  # Add border space
        
        # Set view constraints BEFORE showing popup
        self.view().setMaximumHeight(max_height)
        self.view().setMinimumHeight(min(max_height, item_height * 2))
        
        # Force view size
        self.view().resize(self.width(), max_height)
        
        # Now show the popup
        super().showPopup()
        
        # Additional enforcement after popup is shown
        self.view().setFixedHeight(max_height)
        
        # Try to find and resize the popup container
        popup_container = None
        parent_widget = self.view().parent()
        while parent_widget:
            if isinstance(parent_widget, QFrame) and parent_widget.windowFlags() & Qt.Popup:
                popup_container = parent_widget
                break
            parent_widget = parent_widget.parent()
        
        if popup_container:
            self.popup_container = popup_container  # Store reference
            popup_container.setFixedHeight(max_height + 10)  # Small extra for borders
            popup_container.setMaximumHeight(max_height + 10)
            
            # Position popup correctly below the combo box
            self._position_popup()
            
            # Set popup width to match combo box width
            popup_container.setFixedWidth(self.width())
            
            # Connect scroll events to maintain position
            scrollbar = self.view().verticalScrollBar()
            if scrollbar:
                scrollbar.valueChanged.connect(self._position_popup)
                scrollbar.sliderMoved.connect(self._position_popup)
    
    def _position_popup(self):
        """Position popup correctly below the combo box"""
        if self.popup_container and self.popup_container.isVisible():
            combo_rect = self.rect()
            popup_pos = self.mapToGlobal(combo_rect.bottomLeft())
            self.popup_container.move(popup_pos)
    
    def setMaxVisibleItems(self, count):
        """Set maximum visible items"""
        self.max_visible_items = count
        super().setMaxVisibleItems(count)
    
    def hidePopup(self):
        """Override hidePopup to clean up references"""
        super().hidePopup()
        self.popup_container = None


class LineNumberArea(QWidget):
    """Widget to display line numbers for text edit"""
    
    def __init__(self, text_edit):
        super().__init__(text_edit)
        self.text_edit = text_edit
        
    def sizeHint(self):
        return self.text_edit.lineNumberAreaWidth()
    
    def paintEvent(self, event):
        self.text_edit.lineNumberAreaPaintEvent(event)


class DiffTextEdit(QTextEdit):
    """Custom QTextEdit with line numbers and diff highlighting"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.line_number_area = LineNumberArea(self)
        
        # Disable word wrapping to prevent line number confusion
        self.setLineWrapMode(QTextEdit.NoWrap)
        
        # Connect signals
        self.document().blockCountChanged.connect(self.updateLineNumberAreaWidth)
        self.verticalScrollBar().valueChanged.connect(self.updateLineNumberArea)
        self.textChanged.connect(self.updateLineNumberArea)
        
        self.updateLineNumberAreaWidth(0)
        
        # Set font to monospace for better diff display
        font = QFont("Consolas", 10)
        if not font.exactMatch():
            font = QFont("Monaco", 10)
        if not font.exactMatch():
            font = QFont("Courier New", 10)
        self.setFont(font)
        
        # Set colors for different line types
        self.colors = {
            'added': QColor(200, 255, 200),      # Light green
            'removed': QColor(255, 200, 200),   # Light red
            'changed': QColor(255, 255, 200),   # Light yellow
            'normal': QColor(255, 255, 255),    # White
            'line_number': QColor(128, 128, 128), # Gray
            'highlight': QColor(255, 255, 150)   # Bright yellow for highlighting
        }
        
        # For temporary highlighting
        self.highlight_timer = None
        
    def lineNumberAreaWidth(self):
        """Calculate width needed for line number area"""
        digits = 1
        max_num = max(1, self.document().blockCount())
        while max_num >= 10:
            max_num //= 10
            digits += 1
        
        space = 3 + self.fontMetrics().horizontalAdvance('9') * digits
        return space
    
    def updateLineNumberAreaWidth(self, new_block_count):
        """Update line number area width"""
        self.setViewportMargins(self.lineNumberAreaWidth(), 0, 0, 0)
    
    def updateLineNumberArea(self, value=None):
        """Update line number area when scrolling"""
        self.line_number_area.update()
    
    def resizeEvent(self, event):
        """Handle resize events"""
        super().resizeEvent(event)
        
        cr = self.contentsRect()
        self.line_number_area.setGeometry(
            cr.left(), cr.top(), 
            self.lineNumberAreaWidth(), cr.height()
        )
    
    def lineNumberAreaPaintEvent(self, event):
        """Paint line numbers based on logical text blocks (not visual lines)"""
        painter = QPainter(self.line_number_area)
        painter.fillRect(event.rect(), self.colors['normal'])
        
        # Set text color for line numbers
        painter.setPen(self.colors['line_number'])
        
        # Get document and calculate visible area
        doc = self.document()
        block = doc.firstBlock()
        block_number = 0
        
        # Get viewport rectangle and scroll offset
        viewport_offset = self.viewport().geometry().top() - self.verticalScrollBar().value()
        line_height = self.fontMetrics().height()
        
        # Calculate which blocks are visible
        y_offset = 0
        
        while block.isValid():
            # Calculate the y position of this block
            block_top = y_offset - self.verticalScrollBar().value()
            
            # Only paint if block is in visible area
            if (block_top + line_height >= event.rect().top() and 
                block_top <= event.rect().bottom()):
                
                number = str(block_number + 1)
                painter.drawText(0, block_top, 
                               self.line_number_area.width() - 3, 
                               line_height,
                               Qt.AlignRight, number)
            
            # Move to next block
            block = block.next()
            block_number += 1
            y_offset += line_height
            
            # Stop if we're past the visible area
            if block_top > event.rect().bottom():
                break
    
    def set_diff_content(self, lines: List[str], line_types: List[str]):
        """Set content with diff highlighting"""
        self.clear()
        cursor = self.textCursor()
        
        for line, line_type in zip(lines, line_types):
            # Set background color based on line type
            char_format = QTextCharFormat()
            if line_type in self.colors:
                char_format.setBackground(self.colors[line_type])
            else:
                char_format.setBackground(self.colors['normal'])
            
            cursor.setCharFormat(char_format)
            cursor.insertText(line + '\n')
    
    def highlight_line(self, line_number: int, duration_ms: int = 1500):
        """Temporarily highlight a specific line using extra selections"""
        try:
            # Clear any existing highlights first
            self.remove_highlight()
            
            # Scroll to the line first
            self.scroll_to_line_centered(line_number)
            
            # Get the block for this line
            block = self.document().findBlockByLineNumber(line_number - 1)
            if not block.isValid():
                return
            
            # Create cursor for the line
            cursor = QTextCursor(block)
            cursor.select(QTextCursor.LineUnderCursor)
            
            # Create extra selection for highlighting
            from PyQt5.QtWidgets import QTextEdit
            selection = QTextEdit.ExtraSelection()
            selection.format.setBackground(self.colors['highlight'])
            selection.cursor = cursor
            
            # Apply the extra selection
            self.setExtraSelections([selection])
            
            # Remove highlight after duration
            if hasattr(self, 'highlight_timer') and self.highlight_timer:
                self.highlight_timer.stop()
            
            from PyQt5.QtCore import QTimer
            self.highlight_timer = QTimer(self)
            self.highlight_timer.timeout.connect(self.remove_highlight)
            self.highlight_timer.setSingleShot(True)
            self.highlight_timer.start(duration_ms)
            
        except Exception as e:
            pass  # Silently ignore highlighting errors
    
    def remove_highlight(self):
        """Remove highlight by clearing extra selections"""
        try:
            # Clear all extra selections
            self.setExtraSelections([])
            # Stop timer if running
            if hasattr(self, 'highlight_timer') and self.highlight_timer:
                self.highlight_timer.stop()
        except Exception as e:
            pass  # Silently ignore highlight removal errors
    
    def scroll_to_line_centered(self, line_number: int):
        """Scroll to a specific line and center it in the viewport"""
        try:
            # Get the block for this line (0-based)
            block = self.document().findBlockByLineNumber(line_number - 1)
            if not block.isValid():
                return
            
            # Create cursor and move to the block
            cursor = QTextCursor(block)
            self.setTextCursor(cursor)
            
            # Get viewport height and calculate center position
            viewport_height = self.viewport().height()
            line_height = self.fontMetrics().height()
            
            # Calculate the position to center the line
            target_position = max(0, cursor.position())
            
            # Move to the line and ensure it's visible
            self.setTextCursor(cursor)
            self.ensureCursorVisible()
            
            # Try to center it by scrolling
            scrollbar = self.verticalScrollBar()
            current_value = scrollbar.value()
            
            # Calculate offset to center the line
            lines_to_center = viewport_height // (2 * line_height)
            center_offset = lines_to_center * line_height
            
            # Adjust scroll position
            new_value = max(0, current_value - center_offset + line_height)
            scrollbar.setValue(new_value)
            
        except Exception as e:
            # Fallback to basic scrolling
            self.ensureCursorVisible()


class PreviewWorker(QThread):
    """Worker thread for processing preview"""
    preview_ready = pyqtSignal(str, str, list)  # original_text, masked_text, changed_line_numbers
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
            top_module = self.config_manager.top_module_name
            rules = self.config_manager.get_masking_rules()
            delimiter = self.config_manager.hierarchy_delimiter
            
            if not top_module:
                self.error_occurred.emit("Top Module Name is not configured.")
                return
                
            masking_logic = MaskingLogic(top_module, rules, delimiter)
            
            # Generate preview (process entire file)
            lines = content.split('\n')
            original_lines = []
            masked_lines = []
            changed_line_numbers = []
            
            for line_num, line in enumerate(lines, 1):
                original_lines.append(line)
                masked_line_result = masking_logic.process_line(line)
                # process_line returns (masked_line, is_modified)
                if isinstance(masked_line_result, tuple):
                    masked_line, is_modified = masked_line_result
                    if is_modified:
                        changed_line_numbers.append(line_num)
                else:
                    masked_line = masked_line_result
                    # Check if line was changed by comparing
                    if line != masked_line:
                        changed_line_numbers.append(line_num)
                
                masked_lines.append(masked_line)
            
            original_text = '\n'.join(original_lines)
            masked_text = '\n'.join(masked_lines)
            
            self.preview_ready.emit(original_text, masked_text, changed_line_numbers)
            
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
        """Set text content for comparison with diff highlighting"""
        # Parse text into lines
        original_lines = original_text.split('\n')
        masked_lines = masked_text.split('\n')
        
        # Create line type arrays for diff highlighting
        original_line_types = []
        masked_line_types = []
        
        # Compare lines to identify changes
        for i in range(max(len(original_lines), len(masked_lines))):
            orig_line = original_lines[i] if i < len(original_lines) else ""
            masked_line = masked_lines[i] if i < len(masked_lines) else ""
            
            if orig_line != masked_line:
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
        
        # Navigation state
        self.changed_line_numbers = []
        self.current_change_index = -1
        
        self.setup_ui()
        self.setup_connections()
        self.setup_shortcuts()
        self.populate_file_list()
        
    def setup_ui(self):
        """Setup UI components"""
        self.setWindowTitle("Masking Preview")
        
        # Enable all window buttons (minimize, maximize, close) and make it resizable
        self.setWindowFlags(Qt.Window | Qt.WindowMinimizeButtonHint | 
                           Qt.WindowMaximizeButtonHint | Qt.WindowCloseButtonHint)
        
        # Allow window to be resizable
        self.setSizeGripEnabled(True)
        
        self.setMinimumSize(1000, 600)
        self.resize(1200, 800)
        
        layout = QVBoxLayout(self)
        
        # File selection area
        file_selection_layout = QHBoxLayout()
        
        file_selection_layout.addWidget(QLabel("Select File:"))
        
        # Use custom combo box with fixed height dropdown
        self.file_combo = FixedHeightComboBox()
        self.file_combo.setMinimumWidth(400)
        self.file_combo.setMaxVisibleItems(10)  # Show maximum 10 items before scrolling
        
        # Enable scrollbars for the view
        self.file_combo.view().setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.file_combo.view().setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        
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
        
        # Add navigation controls to the same line
        separator = QFrame()
        separator.setFrameStyle(QFrame.VLine)
        separator.setStyleSheet("color: #ccc;")
        file_selection_layout.addWidget(separator)
        
        self.prev_btn = QPushButton("◀ Prev")
        self.prev_btn.setEnabled(False)
        self.prev_btn.setStyleSheet("""
            QPushButton {
                padding: 6px 12px;
                border: 1px solid #ccc;
                border-radius: 3px;
                background: #f8f9fa;
            }
            QPushButton:hover {
                background: #e9ecef;
            }
            QPushButton:disabled {
                background: #e9ecef;
                color: #999;
            }
        """)
        file_selection_layout.addWidget(self.prev_btn)
        
        # Position indicator
        self.position_label = QLabel("")
        self.position_label.setFont(QFont("Arial", 8))
        self.position_label.setStyleSheet("color: #666666; padding: 0 8px; min-width: 40px;")
        self.position_label.setAlignment(Qt.AlignCenter)
        file_selection_layout.addWidget(self.position_label)
        
        self.next_btn = QPushButton("Next ▶")
        self.next_btn.setEnabled(False)
        self.next_btn.setStyleSheet("""
            QPushButton {
                padding: 6px 12px;
                border: 1px solid #ccc;
                border-radius: 3px;
                background: #f8f9fa;
            }
            QPushButton:hover {
                background: #e9ecef;
            }
            QPushButton:disabled {
                background: #e9ecef;
                color: #999;
            }
        """)
        file_selection_layout.addWidget(self.next_btn)
        
        file_selection_layout.addStretch()
        
        layout.addLayout(file_selection_layout)
        
        # Statistics line below combo box
        self.main_status_label = QLabel("Select a file and click 'Update Preview'")
        self.main_status_label.setFont(QFont("Arial", 8))
        self.main_status_label.setStyleSheet("""
            color: #666666; 
            padding: 2px 4px; 
            border-bottom: 1px solid #e0e0e0;
            max-height: 20px;
            min-height: 16px;
        """)
        self.main_status_label.setMaximumHeight(20)
        layout.addWidget(self.main_status_label)
        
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
        self.prev_btn.clicked.connect(self.go_to_previous_change)
        self.next_btn.clicked.connect(self.go_to_next_change)
        self.close_btn.clicked.connect(self.close)
    
    def setup_shortcuts(self):
        """Setup keyboard shortcuts"""
        # F3: Next change
        next_shortcut = QShortcut(QKeySequence(Qt.Key_F3), self)
        next_shortcut.activated.connect(self.go_to_next_change)
        
        # Shift+F3: Previous change
        prev_shortcut = QShortcut(QKeySequence(Qt.SHIFT + Qt.Key_F3), self)
        prev_shortcut.activated.connect(self.go_to_previous_change)
    
    def go_to_next_change(self):
        """Navigate to next change"""
        if len(self.changed_line_numbers) == 0:
            return
            
        if self.current_change_index < len(self.changed_line_numbers) - 1:
            self.current_change_index += 1
        else:
            return  # Already at the last change
            
        self.scroll_to_change(self.current_change_index)
    
    def go_to_previous_change(self):
        """Navigate to previous change"""
        if len(self.changed_line_numbers) == 0:
            return
            
        if self.current_change_index > 0:
            self.current_change_index -= 1
        else:
            return  # Already at the first change
            
        self.scroll_to_change(self.current_change_index)
    
    def scroll_to_change(self, change_index):
        """Scroll to a specific change and highlight it"""
        if 0 <= change_index < len(self.changed_line_numbers):
            line_number = self.changed_line_numbers[change_index]
            
            # Highlight the line in both text editors
            self.highlight_change_line(line_number)
            
            # Update navigation state after highlighting
            self.update_navigation_state()
    
    def highlight_change_line(self, line_number):
        """Highlight a specific line in both text editors"""
        # Highlight in original text editor
        self.comparison_widget.original_text.highlight_line(line_number)
        
        # Highlight in masked text editor
        self.comparison_widget.masked_text.highlight_line(line_number)
    
    def update_navigation_state(self):
        """Update navigation button states and position indicator"""
        total_changes = len(self.changed_line_numbers)
        
        if total_changes == 0:
            self.prev_btn.setEnabled(False)
            self.next_btn.setEnabled(False)
            self.position_label.setText("")
            return
        
        # Update button states
        self.prev_btn.setEnabled(self.current_change_index > 0)
        self.next_btn.setEnabled(self.current_change_index < total_changes - 1)
        
        # Update position indicator
        if self.current_change_index >= 0:
            self.position_label.setText(f"{self.current_change_index + 1}/{total_changes}")
        else:
            self.position_label.setText("")
        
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
        try:
            current_file = self.file_combo.currentData()
            if not current_file or not os.path.exists(current_file):
                QMessageBox.warning(self, "Error", "Please select a valid file.")
                return
                
            # Validate Top Module Name
            top_module = self.config_manager.top_module_name
            if not top_module:
                QMessageBox.warning(
                    self, 
                    "Configuration Error", 
                    "Top Module Name is not configured.\nPlease set Top Module Name in the main window."
                )
                return
            
            # Start worker thread for preview generation
            self.start_preview_worker(current_file)
            
        except Exception as e:
            QMessageBox.critical(
                self,
                "Preview Error",
                f"Failed to update preview:\n{str(e)}"
            )
    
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
    
    @pyqtSlot(str, str, list)
    def on_preview_ready(self, original_text: str, masked_text: str, changed_lines: list):
        """Preview ready callback"""
        # Set content with diff highlighting
        self.comparison_widget.set_content(original_text, masked_text)
        
        # Update navigation state
        self.changed_line_numbers = changed_lines
        self.current_change_index = 0 if changed_lines else -1
        
        # Update statistics
        total_changes = len(changed_lines)
        if total_changes > 0:
            self.main_status_label.setText(f"Changes: {total_changes}")
            # Auto-navigate to first change
            self.scroll_to_change(0)
        else:
            self.main_status_label.setText("No changes")
            # Update navigation button states even when no changes
            self.update_navigation_state()
        
        # Restore UI state
        self.preview_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
    
    @pyqtSlot(str)
    def on_preview_error(self, error_message: str):
        """Preview error handler"""
        QMessageBox.critical(self, "Preview Error", error_message)
        
        # Clear comparison content and show error in stats
        self.comparison_widget.clear_content()
        self.comparison_widget.stats_label.setText(f"Preview failed: {error_message}")
        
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