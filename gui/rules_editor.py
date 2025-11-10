"""
Rules Editor GUI Component for Log Masking Tool

This module provides a table-based interface for dynamically editing masking rules
and setting the top module name for SoC hierarchy path masking.
"""

from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
                            QPushButton, QTableView, QAbstractItemView, QMessageBox, 
                            QHeaderView, QGroupBox, QFormLayout, QTextEdit, 
                            QSplitter, QFrame)
from PyQt5.QtCore import (Qt, QAbstractTableModel, QModelIndex, pyqtSignal, 
                         QVariant)
from PyQt5.QtGui import QFont, QIcon
import re
from typing import List, Dict, Optional, Tuple


class RulesTableModel(QAbstractTableModel):
    """
    Table model for managing masking rules with pattern and replacement columns
    """
    
    # Custom signals
    rules_changed = pyqtSignal()  # Emitted when rules are modified
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._rules = []  # List of {"pattern": str, "replacement": str}
        self._headers = ["Pattern", "Replacement", "Valid"]
    
    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        """Return number of rules"""
        return len(self._rules)
    
    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:
        """Return number of columns"""
        return len(self._headers)
    
    def headerData(self, section: int, orientation: Qt.Orientation, role: int):
        """Return header data"""
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            return self._headers[section]
        return None
    
    def data(self, index: QModelIndex, role: int):
        """Return data for given index and role"""
        if not index.isValid() or index.row() >= len(self._rules):
            return None
        
        rule = self._rules[index.row()]
        col = index.column()
        
        if role == Qt.DisplayRole or role == Qt.EditRole:
            if col == 0:  # Pattern
                return rule.get('pattern', '')
            elif col == 1:  # Replacement
                return rule.get('replacement', '')
            elif col == 2:  # Valid
                return "✓" if self._is_valid_pattern(rule.get('pattern', '')) else "✗"
        
        elif role == Qt.ToolTipRole:
            if col == 0:
                pattern = rule.get('pattern', '')
                if self._is_valid_pattern(pattern):
                    return f"Valid regex pattern: {pattern}"
                else:
                    return f"Invalid regex pattern: {pattern}"
            elif col == 1:
                return f"Replacement text: {rule.get('replacement', '')}"
            elif col == 2:
                return "Pattern validity status"
        
        elif role == Qt.TextAlignmentRole:
            if col == 2:  # Center align the validity column
                return Qt.AlignCenter
        
        return None
    
    def setData(self, index: QModelIndex, value, role: int) -> bool:
        """Set data for given index"""
        if not index.isValid() or index.row() >= len(self._rules):
            return False
        
        if role == Qt.EditRole:
            col = index.column()
            if col == 0:  # Pattern
                self._rules[index.row()]['pattern'] = str(value)
                # Update validity column as well
                validity_index = self.index(index.row(), 2)
                self.dataChanged.emit(index, validity_index)
                self.rules_changed.emit()
                return True
            elif col == 1:  # Replacement
                self._rules[index.row()]['replacement'] = str(value)
                self.dataChanged.emit(index, index)
                self.rules_changed.emit()
                return True
        
        return False
    
    def flags(self, index: QModelIndex) -> Qt.ItemFlags:
        """Return flags for given index"""
        if not index.isValid():
            return Qt.NoItemFlags
        
        flags = Qt.ItemIsEnabled | Qt.ItemIsSelectable
        
        # Only pattern and replacement columns are editable
        if index.column() < 2:
            flags |= Qt.ItemIsEditable
        
        return flags
    
    def insertRows(self, row: int, count: int, parent: QModelIndex = QModelIndex()) -> bool:
        """Insert new rows"""
        self.beginInsertRows(parent, row, row + count - 1)
        
        for i in range(count):
            self._rules.insert(row + i, {'pattern': '', 'replacement': ''})
        
        self.endInsertRows()
        self.rules_changed.emit()
        return True
    
    def removeRows(self, row: int, count: int, parent: QModelIndex = QModelIndex()) -> bool:
        """Remove rows"""
        if row < 0 or row >= len(self._rules) or count <= 0:
            return False
        
        self.beginRemoveRows(parent, row, row + count - 1)
        
        for i in range(count):
            if row < len(self._rules):
                self._rules.pop(row)
        
        self.endRemoveRows()
        self.rules_changed.emit()
        return True
    
    def get_rules(self) -> List[Dict[str, str]]:
        """Get current list of rules"""
        return self._rules.copy()
    
    def set_rules(self, rules: List[Dict[str, str]]) -> None:
        """Set rules list"""
        self.beginResetModel()
        self._rules = rules.copy()
        self.endResetModel()
        self.rules_changed.emit()
    
    def add_rule(self, pattern: str, replacement: str) -> None:
        """Add a new rule"""
        self.insertRows(len(self._rules), 1)
        last_row = len(self._rules) - 1
        self.setData(self.index(last_row, 0), pattern, Qt.EditRole)
        self.setData(self.index(last_row, 1), replacement, Qt.EditRole)
    
    def _is_valid_pattern(self, pattern: str) -> bool:
        """Check if a regex pattern is valid"""
        if not pattern:
            return False
        
        try:
            re.compile(pattern)
            return True
        except re.error:
            return False
    
    def validate_all_rules(self) -> Tuple[bool, List[str]]:
        """Validate all rules and return errors"""
        errors = []
        
        for i, rule in enumerate(self._rules):
            pattern = rule.get('pattern', '')
            replacement = rule.get('replacement', '')
            
            if not pattern:
                errors.append(f"Rule {i+1}: Pattern is empty")
            elif not self._is_valid_pattern(pattern):
                errors.append(f"Rule {i+1}: Invalid regex pattern")
            
            if not replacement:
                errors.append(f"Rule {i+1}: Replacement is empty")
        
        return len(errors) == 0, errors


class PreviewWidget(QWidget):
    """
    Widget for previewing masking results
    """
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
    
    def _setup_ui(self):
        """Set up the preview interface"""
        layout = QVBoxLayout(self)
        
        # Title
        title = QLabel("Masking Preview")
        title.setFont(QFont("Arial", 10, QFont.Bold))
        layout.addWidget(title)
        
        # Input text area
        input_label = QLabel("Sample Input:")
        layout.addWidget(input_label)
        
        self.input_text = QTextEdit()
        self.input_text.setMaximumHeight(100)
        self.input_text.setPlaceholderText("Enter sample log text to preview masking...")
        layout.addWidget(self.input_text)
        
        # Output text area
        output_label = QLabel("Masked Output:")
        layout.addWidget(output_label)
        
        self.output_text = QTextEdit()
        self.output_text.setMaximumHeight(100)
        self.output_text.setReadOnly(True)
        self.output_text.setStyleSheet("background-color: #f0f0f0;")
        layout.addWidget(self.output_text)
        
        # Preview button
        self.preview_btn = QPushButton("Update Preview")
        layout.addWidget(self.preview_btn)
    
    def set_preview_text(self, original: str, masked: str):
        """Set the preview text"""
        self.input_text.setPlainText(original)
        self.output_text.setPlainText(masked)


class RulesEditor(QWidget):
    """
    Main rules editor widget with top module name setting and rules table
    """
    
    # Signals
    rules_updated = pyqtSignal(list)  # Emitted when rules are changed
    top_module_changed = pyqtSignal(str)  # Emitted when top module name changes
    preview_requested = pyqtSignal(str, str, list)  # (top_module, sample_text, rules)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.rules_model = RulesTableModel()
        self._setup_ui()
        self._connect_signals()
    
    def _setup_ui(self):
        """Set up the user interface"""
        main_layout = QVBoxLayout(self)
        
        # Create splitter for resizable sections
        splitter = QSplitter(Qt.Vertical)
        main_layout.addWidget(splitter)
        
        # Top module configuration section
        top_section = self._create_top_module_section()
        splitter.addWidget(top_section)
        
        # Rules table section
        rules_section = self._create_rules_section()
        splitter.addWidget(rules_section)
        
        # Preview section
        preview_section = self._create_preview_section()
        splitter.addWidget(preview_section)
        
        # Set initial splitter sizes
        splitter.setSizes([150, 300, 200])
    
    def _create_top_module_section(self) -> QWidget:
        """Create top module configuration section"""
        group_box = QGroupBox("SoC Hierarchy Configuration")
        layout = QFormLayout(group_box)
        
        # Top module name input
        self.top_module_edit = QLineEdit()
        self.top_module_edit.setPlaceholderText("e.g., hdl_top, tb_top, tbench_top")
        self.top_module_edit.setToolTip("Enter the top module name for hierarchy path masking")
        layout.addRow("Top Module Name:", self.top_module_edit)
        
        # Explanation label
        explanation = QLabel("The top module name is used to identify SoC hierarchy paths.\n"
                           "Example: 'hdl_top.cpu.alu.adder.signal' → 'hdl_top.*.*.*.signal'")
        explanation.setWordWrap(True)
        explanation.setStyleSheet("color: gray; font-style: italic;")
        layout.addWidget(explanation)
        
        return group_box
    
    def _create_rules_section(self) -> QWidget:
        """Create rules table section"""
        group_box = QGroupBox("Custom Masking Rules")
        layout = QVBoxLayout(group_box)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        self.add_rule_btn = QPushButton("Add Rule")
        self.remove_rule_btn = QPushButton("Remove Selected")
        self.clear_rules_btn = QPushButton("Clear All")
        
        button_layout.addWidget(self.add_rule_btn)
        button_layout.addWidget(self.remove_rule_btn)
        button_layout.addWidget(self.clear_rules_btn)
        button_layout.addStretch()
        
        layout.addLayout(button_layout)
        
        # Rules table
        self.rules_table = QTableView()
        self.rules_table.setModel(self.rules_model)
        self.rules_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.rules_table.setAlternatingRowColors(True)
        
        # Configure column widths
        header = self.rules_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)  # Pattern column stretches
        header.setSectionResizeMode(1, QHeaderView.Stretch)  # Replacement column stretches
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)  # Valid column fixed
        
        layout.addWidget(self.rules_table)
        
        # Quick add section
        quick_add_layout = QHBoxLayout()
        
        self.pattern_edit = QLineEdit()
        self.pattern_edit.setPlaceholderText("Pattern (regex or plain text)")
        
        self.replacement_edit = QLineEdit()
        self.replacement_edit.setPlaceholderText("Replacement text")
        
        self.quick_add_btn = QPushButton("Quick Add")
        
        quick_add_layout.addWidget(QLabel("Pattern:"))
        quick_add_layout.addWidget(self.pattern_edit)
        quick_add_layout.addWidget(QLabel("Replace with:"))
        quick_add_layout.addWidget(self.replacement_edit)
        quick_add_layout.addWidget(self.quick_add_btn)
        
        layout.addLayout(quick_add_layout)
        
        return group_box
    
    def _create_preview_section(self) -> QWidget:
        """Create preview section"""
        self.preview_widget = PreviewWidget()
        return self.preview_widget
    
    def _connect_signals(self):
        """Connect widget signals"""
        # Top module name changes
        self.top_module_edit.textChanged.connect(self._on_top_module_changed)
        
        # Rules table buttons
        self.add_rule_btn.clicked.connect(self._add_rule)
        self.remove_rule_btn.clicked.connect(self._remove_selected_rules)
        self.clear_rules_btn.clicked.connect(self._clear_all_rules)
        
        # Quick add functionality
        self.quick_add_btn.clicked.connect(self._quick_add_rule)
        self.pattern_edit.returnPressed.connect(self._quick_add_rule)
        self.replacement_edit.returnPressed.connect(self._quick_add_rule)
        
        # Rules model changes
        self.rules_model.rules_changed.connect(self._on_rules_changed)
        
        # Preview functionality
        self.preview_widget.preview_btn.clicked.connect(self._update_preview)
        self.preview_widget.input_text.textChanged.connect(self._update_preview)
    
    def _on_top_module_changed(self):
        """Handle top module name changes"""
        top_module = self.top_module_edit.text().strip()
        self.top_module_changed.emit(top_module)
        self._update_preview()
    
    def _add_rule(self):
        """Add a new empty rule"""
        self.rules_model.add_rule("", "")
        
        # Select the new row for editing
        last_row = self.rules_model.rowCount() - 1
        index = self.rules_model.index(last_row, 0)
        self.rules_table.setCurrentIndex(index)
        self.rules_table.edit(index)
    
    def _remove_selected_rules(self):
        """Remove selected rules"""
        selection = self.rules_table.selectionModel()
        if not selection.hasSelection():
            QMessageBox.information(self, "No Selection", "Please select rules to remove.")
            return
        
        selected_rows = []
        for index in selection.selectedRows():
            selected_rows.append(index.row())
        
        # Sort in reverse order to remove from bottom to top
        selected_rows.sort(reverse=True)
        
        for row in selected_rows:
            self.rules_model.removeRows(row, 1)
    
    def _clear_all_rules(self):
        """Clear all rules after confirmation"""
        if self.rules_model.rowCount() == 0:
            return
        
        reply = QMessageBox.question(
            self, 
            "Clear All Rules", 
            "Are you sure you want to remove all masking rules?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.rules_model.set_rules([])
    
    def _quick_add_rule(self):
        """Add rule from quick add fields"""
        pattern = self.pattern_edit.text().strip()
        replacement = self.replacement_edit.text().strip()
        
        if not pattern:
            QMessageBox.warning(self, "Invalid Input", "Pattern cannot be empty.")
            return
        
        if not replacement:
            QMessageBox.warning(self, "Invalid Input", "Replacement cannot be empty.")
            return
        
        # Validate pattern
        try:
            re.compile(pattern)
        except re.error as e:
            QMessageBox.warning(self, "Invalid Pattern", f"Invalid regex pattern: {e}")
            return
        
        # Add the rule
        self.rules_model.add_rule(pattern, replacement)
        
        # Clear quick add fields
        self.pattern_edit.clear()
        self.replacement_edit.clear()
        self.pattern_edit.setFocus()
    
    def _on_rules_changed(self):
        """Handle rules changes"""
        rules = self.rules_model.get_rules()
        self.rules_updated.emit(rules)
        self._update_preview()
    
    def _update_preview(self):
        """Update the masking preview"""
        top_module = self.top_module_edit.text().strip()
        sample_text = self.preview_widget.input_text.toPlainText()
        rules = self.rules_model.get_rules()
        
        if sample_text:
            self.preview_requested.emit(top_module, sample_text, rules)
    
    def set_top_module_name(self, name: str):
        """Set the top module name"""
        self.top_module_edit.setText(name)
    
    def get_top_module_name(self) -> str:
        """Get the current top module name"""
        return self.top_module_edit.text().strip()
    
    def set_rules(self, rules: List[Dict[str, str]]):
        """Set the masking rules"""
        self.rules_model.set_rules(rules)
    
    def get_rules(self) -> List[Dict[str, str]]:
        """Get the current masking rules"""
        return self.rules_model.get_rules()
    
    def validate_configuration(self) -> Tuple[bool, List[str]]:
        """Validate current configuration"""
        errors = []
        
        # Validate top module name
        top_module = self.get_top_module_name()
        if not top_module:
            errors.append("Top module name is required")
        elif not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', top_module):
            errors.append("Top module name must be a valid identifier")
        
        # Validate rules
        rules_valid, rule_errors = self.rules_model.validate_all_rules()
        errors.extend(rule_errors)
        
        return len(errors) == 0, errors


# For testing purposes
if __name__ == "__main__":
    import sys
    from PyQt5.QtWidgets import QApplication, QMainWindow
    
    app = QApplication(sys.argv)
    
    # Create test window
    window = QMainWindow()
    rules_editor = RulesEditor()
    
    # Connect signals for testing
    def on_rules_updated(rules):
        print(f"Rules updated: {rules}")
    
    def on_top_module_changed(name):
        print(f"Top module changed: {name}")
    
    def on_preview_requested(top_module, sample_text, rules):
        print(f"Preview requested: {top_module}, {sample_text}, {rules}")
    
    rules_editor.rules_updated.connect(on_rules_updated)
    rules_editor.top_module_changed.connect(on_top_module_changed)
    rules_editor.preview_requested.connect(on_preview_requested)
    
    # Set some test data
    rules_editor.set_top_module_name("hdl_top")
    rules_editor.set_rules([
        {"pattern": "secret", "replacement": "***"},
        {"pattern": r"project_\w+", "replacement": "PROJECT_***"}
    ])
    
    window.setCentralWidget(rules_editor)
    window.setWindowTitle("Rules Editor Test")
    window.resize(800, 700)
    window.show()
    
    sys.exit(app.exec_())