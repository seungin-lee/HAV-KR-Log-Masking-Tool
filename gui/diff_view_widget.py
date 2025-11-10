"""
Diff View Widget for Log Masking Preview

This module provides a side-by-side diff view widget that highlights
changes between original and masked text, similar to IDE diff viewers.
"""

from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                            QTextEdit, QPushButton, QSplitter, QScrollArea,
                            QFrame, QGroupBox)
from PyQt5.QtCore import Qt, pyqtSignal, QTimer
from PyQt5.QtGui import (QFont, QTextCharFormat, QColor, QPalette, 
                        QTextCursor, QTextDocument, QPainter, QFontMetrics)
import difflib
from typing import List, Tuple, Optional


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
        
        # Connect signals
        self.document().blockCountChanged.connect(self.updateLineNumberAreaWidth)
        self.verticalScrollBar().valueChanged.connect(self.updateLineNumberArea)
        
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
            'line_number': QColor(128, 128, 128) # Gray
        }
        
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
        """Paint line numbers"""
        painter = QPainter(self.line_number_area)
        painter.fillRect(event.rect(), self.colors['normal'])
        
        block = self.document().firstBlock()
        block_number = 0
        
        # Calculate which blocks are visible
        viewport_rect = self.viewport().rect()
        scroll_value = self.verticalScrollBar().value()
        
        # Set text color for line numbers
        painter.setPen(self.colors['line_number'])
        
        y = 0
        line_height = self.fontMetrics().height()
        
        while block.isValid():
            if y >= event.rect().top() - line_height and y <= event.rect().bottom() + line_height:
                number = str(block_number + 1)
                painter.drawText(0, y, 
                               self.line_number_area.width() - 3, 
                               line_height,
                               Qt.AlignRight, number)
            
            block = block.next()
            block_number += 1
            y += line_height
            
            if y > event.rect().bottom():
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


class DiffViewWidget(QWidget):
    """
    Enhanced diff view widget showing side-by-side comparison
    with syntax highlighting for changes
    """
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        
    def _setup_ui(self):
        """Set up the diff view interface"""
        layout = QVBoxLayout(self)
        
        # Title section
        title_frame = QFrame()
        title_layout = QHBoxLayout(title_frame)
        
        title = QLabel("Masking Preview (Diff View)")
        title.setFont(QFont("Arial", 12, QFont.Bold))
        title_layout.addWidget(title)
        
        title_layout.addStretch()
        
        # Update button
        self.update_btn = QPushButton("Update Preview")
        self.update_btn.setStyleSheet("""
            QPushButton {
                background-color: #007bff;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #0056b3;
            }
        """)
        title_layout.addWidget(self.update_btn)
        
        layout.addWidget(title_frame)
        
        # Input section
        input_group = QGroupBox("Sample Input")
        input_layout = QVBoxLayout(input_group)
        
        self.input_text = QTextEdit()
        self.input_text.setMaximumHeight(120)
        self.input_text.setPlaceholderText(
            "Enter sample log text to preview masking...\n"
            "Example: hdl_top.cpu.alu.adder.signal_name with secret_data"
        )
        
        # Set monospace font for input
        font = QFont("Consolas", 10)
        if not font.exactMatch():
            font = QFont("Courier New", 10)
        self.input_text.setFont(font)
        
        input_layout.addWidget(self.input_text)
        layout.addWidget(input_group)
        
        # Diff view section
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
        self.diff_splitter.setSizes([400, 400])  # Equal width
        
        diff_layout.addWidget(self.diff_splitter)
        
        # Statistics section
        self.stats_label = QLabel("Ready to preview masking changes...")
        self.stats_label.setStyleSheet("""
            QLabel {
                color: #6c757d;
                font-style: italic;
                padding: 8px;
                background-color: #f8f9fa;
                border-radius: 4px;
            }
        """)
        diff_layout.addWidget(self.stats_label)
        
        layout.addWidget(diff_group)
        
        # Connect signals
        self.input_text.textChanged.connect(self._on_input_changed)
        
        # Auto-update timer
        self.update_timer = QTimer()
        self.update_timer.setSingleShot(True)
        self.update_timer.timeout.connect(self._request_update)
        
    def _on_input_changed(self):
        """Handle input text changes with debounce"""
        self.update_timer.stop()
        self.update_timer.start(500)  # 500ms delay
    
    def _request_update(self):
        """Request update from parent"""
        if hasattr(self.parent(), '_update_preview'):
            self.parent()._update_preview()
    
    def set_preview_content(self, original: str, masked: str):
        """Set diff content with highlighting"""
        if not original.strip():
            self._show_empty_state()
            return
        
        original_lines = original.splitlines()
        masked_lines = masked.splitlines()
        
        # Calculate diff statistics
        changes = 0
        additions = 0
        deletions = 0
        
        # Generate diff using difflib
        differ = difflib.unified_diff(
            original_lines, masked_lines,
            fromfile='Original', tofile='Masked',
            lineterm=''
        )
        
        # Process diff and create highlighted content
        original_display = []
        original_types = []
        masked_display = []
        masked_types = []
        
        # Simple line-by-line comparison
        max_lines = max(len(original_lines), len(masked_lines))
        
        for i in range(max_lines):
            orig_line = original_lines[i] if i < len(original_lines) else ""
            mask_line = masked_lines[i] if i < len(masked_lines) else ""
            
            if orig_line == mask_line:
                # No change
                original_display.append(orig_line)
                original_types.append('normal')
                masked_display.append(mask_line)
                masked_types.append('normal')
            else:
                # Changed line
                original_display.append(orig_line)
                original_types.append('removed' if orig_line else 'normal')
                masked_display.append(mask_line)
                masked_types.append('added' if mask_line else 'normal')
                changes += 1
        
        # Set content in diff text edits
        self.original_text.set_diff_content(original_display, original_types)
        self.masked_text.set_diff_content(masked_display, masked_types)
        
        # Update statistics
        total_lines = len(original_lines)
        if changes > 0:
            self.stats_label.setText(
                f"📊 {changes} lines modified out of {total_lines} total lines "
                f"({changes/total_lines*100:.1f}% change rate)"
            )
            self.stats_label.setStyleSheet("""
                QLabel {
                    color: #155724;
                    background-color: #d4edda;
                    border: 1px solid #c3e6cb;
                    font-style: normal;
                    font-weight: bold;
                    padding: 8px;
                    border-radius: 4px;
                }
            """)
        else:
            self.stats_label.setText("ℹ️ No changes detected - text will remain unchanged")
            self.stats_label.setStyleSheet("""
                QLabel {
                    color: #0c5460;
                    background-color: #d1ecf1;
                    border: 1px solid #bee5eb;
                    font-style: italic;
                    padding: 8px;
                    border-radius: 4px;
                }
            """)
    
    def _show_empty_state(self):
        """Show empty state message"""
        self.original_text.clear()
        self.masked_text.clear()
        self.stats_label.setText("Enter sample text above to see masking preview...")
        self.stats_label.setStyleSheet("""
            QLabel {
                color: #6c757d;
                font-style: italic;
                padding: 8px;
                background-color: #f8f9fa;
                border-radius: 4px;
            }
        """)
    
    def get_sample_text(self) -> str:
        """Get current sample input text"""
        return self.input_text.toPlainText()


# For testing purposes
if __name__ == "__main__":
    import sys
    from PyQt5.QtWidgets import QApplication, QMainWindow
    
    app = QApplication(sys.argv)
    
    # Create test window
    window = QMainWindow()
    diff_widget = DiffViewWidget()
    
    # Test with sample data
    original = """hdl_top.cpu.alu.adder.signal_name: ERROR
project_alpha contains secret_data
hdl_top.memory.controller.bus.data_line: INFO
Normal log line without changes"""
    
    masked = """hdl_top.*.*.*.signal_name: ERROR
PROJECT_*** contains ***MASKED***
hdl_top.*.*.*.data_line: INFO
Normal log line without changes"""
    
    diff_widget.input_text.setPlainText(original)
    diff_widget.set_preview_content(original, masked)
    
    window.setCentralWidget(diff_widget)
    window.setWindowTitle("Diff View Preview Test")
    window.resize(1000, 700)
    window.show()
    
    sys.exit(app.exec_())