"""
Rules Editor GUI Component for Log Masking Tool

This module provides a table-based interface for dynamically editing masking rules
and setting the top module name for SoC hierarchy path masking.
"""

from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
                            QPushButton, QTableView, QAbstractItemView, QMessageBox, 
                            QHeaderView, QGroupBox, QFormLayout, QTextEdit, 
                            QSplitter, QFrame, QComboBox, QCheckBox)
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
    
    def move_rule_up(self, row: int) -> bool:
        """Move rule up one position"""
        if row <= 0 or row >= len(self._rules):
            return False
        
        # Use beginMoveRows for proper model notification
        if self.beginMoveRows(QModelIndex(), row, row, QModelIndex(), row - 1):
            # Swap rules
            self._rules[row], self._rules[row - 1] = self._rules[row - 1], self._rules[row]
            self.endMoveRows()
            self.rules_changed.emit()
            return True
        return False
    
    def move_rule_down(self, row: int) -> bool:
        """Move rule down one position"""
        if row < 0 or row >= len(self._rules) - 1:
            return False
        
        # Use beginMoveRows for proper model notification
        # Moving row to row+2 position (after row+1)
        if self.beginMoveRows(QModelIndex(), row, row, QModelIndex(), row + 2):
            # Swap rules
            self._rules[row], self._rules[row + 1] = self._rules[row + 1], self._rules[row]
            self.endMoveRows()
            self.rules_changed.emit()
            return True
        return False
    
    def can_move_up(self, row: int) -> bool:
        """Check if rule can be moved up"""
        return row > 0 and row < len(self._rules)
    
    def can_move_down(self, row: int) -> bool:
        """Check if rule can be moved down"""
        return row >= 0 and row < len(self._rules) - 1
    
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


class RulesEditor(QWidget):
    """
    Main rules editor widget with top module name setting and rules table
    """
    
    # Signals
    rules_updated = pyqtSignal(list)  # Emitted when rules are changed
    top_module_changed = pyqtSignal(str)  # Emitted when top module name changes
    delimiter_changed = pyqtSignal(str)  # Emitted when hierarchy delimiter changes
    flattening_changed = pyqtSignal(bool)  # Emitted when flattening option changes
    load_config_requested = pyqtSignal()  # Emitted when load button is clicked
    save_config_requested = pyqtSignal()  # Emitted when save button is clicked
    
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
        
        # Hierarchy delimiter selection
        self.delimiter_combo = QComboBox()
        self.delimiter_combo.addItem(". (Dot)", ".")
        self.delimiter_combo.addItem("/ (Slash)", "/")
        self.delimiter_combo.setToolTip("Select the delimiter used in hierarchy paths")
        layout.addRow("Path Delimiter:", self.delimiter_combo)
        
        # Flattening masking checkbox
        self.flattening_checkbox = QCheckBox("Mask Flattening Paths")
        self.flattening_checkbox.setToolTip(
            "Enable to mask flattened paths like 'tb_dut_a_b_c.d.e' → 'tb_dut<FLATTENING>.*.e'"
        )
        layout.addRow("", self.flattening_checkbox)
        
        # Explanation label
        explanation = QLabel("The top module name is used to identify SoC hierarchy paths.\n"
                           "Example: 'hdl_top.cpu.alu.adder.signal' → 'hdl_top.*.*.*.signal'\n"
                           "Flattening: 'tb_dut_a_b_c.d.e' → 'tb_dut<FLATTENING>.*.e'")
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
        
        # Order control buttons
        self.move_up_btn = QPushButton("↑ Move Up")
        self.move_down_btn = QPushButton("↓ Move Down")
        self.move_up_btn.setToolTip("Move selected rule up")
        self.move_down_btn.setToolTip("Move selected rule down")
        self.move_up_btn.setEnabled(False)
        self.move_down_btn.setEnabled(False)
        
        self.load_config_btn = QPushButton("Load Configuration")
        self.save_config_btn = QPushButton("Save Configuration")
        
        self.load_config_btn.setStyleSheet("QPushButton { font-weight: bold; color: #006600; }")
        self.save_config_btn.setStyleSheet("QPushButton { font-weight: bold; color: #0066cc; }")
        
        button_layout.addWidget(self.add_rule_btn)
        button_layout.addWidget(self.remove_rule_btn)
        button_layout.addWidget(self.clear_rules_btn)
        button_layout.addWidget(self.move_up_btn)
        button_layout.addWidget(self.move_down_btn)
        button_layout.addStretch()
        button_layout.addWidget(self.load_config_btn)
        button_layout.addWidget(self.save_config_btn)
        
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
    

    
    def _connect_signals(self):
        """Connect widget signals"""
        # Top module name changes
        self.top_module_edit.textChanged.connect(self._on_top_module_changed)
        
        # Delimiter changes
        self.delimiter_combo.currentTextChanged.connect(self._on_delimiter_changed)
        
        # Flattening option changes
        self.flattening_checkbox.stateChanged.connect(self._on_flattening_changed)
        
        # Rules table buttons
        self.add_rule_btn.clicked.connect(self._add_rule)
        self.remove_rule_btn.clicked.connect(self._remove_selected_rules)
        self.clear_rules_btn.clicked.connect(self._clear_all_rules)
        self.move_up_btn.clicked.connect(self._move_rule_up)
        self.move_down_btn.clicked.connect(self._move_rule_down)
        self.load_config_btn.clicked.connect(self._load_config)
        self.save_config_btn.clicked.connect(self._save_config)
        
        # Selection changes
        self.rules_table.selectionModel().selectionChanged.connect(self._on_selection_changed)
        
        # Quick add functionality
        self.quick_add_btn.clicked.connect(self._quick_add_rule)
        self.pattern_edit.returnPressed.connect(self._quick_add_rule)
        self.replacement_edit.returnPressed.connect(self._quick_add_rule)
        
        # Rules model changes
        self.rules_model.rules_changed.connect(self._on_rules_changed)
    
    def _on_top_module_changed(self):
        """Handle top module name changes"""
        top_module = self.top_module_edit.text().strip()
        self.top_module_changed.emit(top_module)
    
    def _on_delimiter_changed(self):
        """Handle delimiter selection changes"""
        delimiter = self.delimiter_combo.currentData()
        if delimiter:
            self.delimiter_changed.emit(delimiter)
    
    def _on_flattening_changed(self):
        """Handle flattening option changes"""
        is_enabled = self.flattening_checkbox.isChecked()
        self.flattening_changed.emit(is_enabled)
    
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
    
    def _move_rule_up(self):
        """Move selected rule up"""
        selection = self.rules_table.selectionModel()
        if not selection.hasSelection():
            return
        
        current_row = selection.currentIndex().row()
        if self.rules_model.move_rule_up(current_row):
            # Maintain selection on moved row
            new_index = self.rules_model.index(current_row - 1, 0)
            self.rules_table.setCurrentIndex(new_index)
            self._update_move_buttons()
    
    def _move_rule_down(self):
        """Move selected rule down"""
        selection = self.rules_table.selectionModel()
        if not selection.hasSelection():
            return
        
        current_row = selection.currentIndex().row()
        if self.rules_model.move_rule_down(current_row):
            # Maintain selection on moved row
            new_index = self.rules_model.index(current_row + 1, 0)
            self.rules_table.setCurrentIndex(new_index)
            self._update_move_buttons()
    
    def _on_selection_changed(self):
        """Handle selection changes to update button states"""
        self._update_move_buttons()
    
    def _update_move_buttons(self):
        """Update move up/down button states based on selection"""
        selection = self.rules_table.selectionModel()
        
        if not selection.hasSelection():
            self.move_up_btn.setEnabled(False)
            self.move_down_btn.setEnabled(False)
            return
        
        current_row = selection.currentIndex().row()
        self.move_up_btn.setEnabled(self.rules_model.can_move_up(current_row))
        self.move_down_btn.setEnabled(self.rules_model.can_move_down(current_row))
    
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
    
    def _load_config(self):
        """Handle load configuration button click"""
        self.load_config_requested.emit()
    
    def _save_config(self):
        """Handle save configuration button click"""
        self.save_config_requested.emit()
    
    def set_top_module_name(self, name: str):
        """Set the top module name"""
        self.top_module_edit.setText(name)
    
    def get_top_module_name(self) -> str:
        """Get the current top module name"""
        return self.top_module_edit.text().strip()
    
    def set_hierarchy_delimiter(self, delimiter: str):
        """Set the hierarchy delimiter"""
        index = self.delimiter_combo.findData(delimiter)
        if index >= 0:
            self.delimiter_combo.setCurrentIndex(index)
    
    def get_hierarchy_delimiter(self) -> str:
        """Get the current hierarchy delimiter"""
        return self.delimiter_combo.currentData() or "."
    
    def set_mask_flattening(self, enabled: bool):
        """Set the mask flattening option"""
        self.flattening_checkbox.setChecked(enabled)
    
    def get_mask_flattening(self) -> bool:
        """Get the current mask flattening option"""
        return self.flattening_checkbox.isChecked()
    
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