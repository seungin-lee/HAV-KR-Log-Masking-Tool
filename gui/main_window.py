"""
Main Window for Log Masking GUI Tool

This module provides the main application window that integrates all components:
- File selection interface
- Rules editor
- Progress monitoring
- Processing control
"""

from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                            QSplitter, QPushButton, QProgressBar, QLabel, 
                            QStatusBar, QMenuBar, QAction, QMessageBox, 
                            QFileDialog, QTextEdit, QTabWidget, QGroupBox,
                            QCheckBox, QSpinBox, QFrame, QLineEdit, QDialog)
from PyQt5.QtCore import Qt, pyqtSignal, QTimer, QThread
from PyQt5.QtGui import QIcon, QFont, QPixmap
import os
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))
from app_info import AppInfo
from typing import List, Dict, Optional
import time

# Import our custom modules
from config.config_manager import ConfigManager
from logic.masking_logic import MaskingLogic
from logic.worker_thread import MaskingWorkerThread, validate_file_list, estimate_processing_time
from logic.file_structure_manager import prepare_safe_output_structure
from .file_selector import FileSelector
from .rules_editor import RulesEditor
from .conflict_dialog import FileConflictDialog
from .preview_window import PreviewWindow
from .message_utils import show_scrollable_message, show_scrollable_question


class ProcessingControlWidget(QWidget):
    """
    Widget for controlling masking process execution and monitoring progress
    """
    
    # Signals
    start_processing = pyqtSignal()
    stop_processing = pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        self._is_processing = False
    
    def _setup_ui(self):
        """Set up the processing control interface"""
        layout = QVBoxLayout(self)
        
        # Output directory selection
        output_group = QGroupBox("Output Settings")
        output_layout = QVBoxLayout(output_group)
        
        # Output directory selection
        dir_layout = QHBoxLayout()
        dir_layout.addWidget(QLabel("Output Directory:"))
        
        self.output_dir_edit = QLineEdit()
        self.output_dir_edit.setPlaceholderText("Leave empty for default (./output_masking)")
        dir_layout.addWidget(self.output_dir_edit)
        
        self.browse_btn = QPushButton("Browse...")
        self.browse_btn.clicked.connect(self._browse_output_directory)
        dir_layout.addWidget(self.browse_btn)
        
        output_layout.addLayout(dir_layout)
        layout.addWidget(output_group)
        
        # Control buttons
        button_layout = QHBoxLayout()
        
        self.start_btn = QPushButton("Start Masking")
        self.start_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                padding: 10px 20px;
                font-size: 14px;
                font-weight: bold;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """)
        
        self.preview_btn = QPushButton("Preview")
        self.preview_btn.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border: none;
                padding: 10px 20px;
                font-size: 14px;
                font-weight: bold;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """)
        
        self.stop_btn = QPushButton("Stop Processing")
        self.stop_btn.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                border: none;
                padding: 10px 20px;
                font-size: 14px;
                font-weight: bold;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #da190b;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """)
        self.stop_btn.setEnabled(False)
        
        button_layout.addWidget(self.start_btn)
        button_layout.addWidget(self.preview_btn)
        button_layout.addWidget(self.stop_btn)
        button_layout.addStretch()
        
        layout.addLayout(button_layout)
        
        # Safety notice - no options needed since behavior is fixed by spec
        safety_group = QGroupBox("Output Safety")
        safety_layout = QVBoxLayout(safety_group)
        
        # Important notice about file safety
        notice_label = QLabel("Original files are NEVER modified - all output goes to separate directory")
        notice_label.setStyleSheet("color: #2196F3; font-weight: bold; font-size: 12px; margin: 5px 0;")
        safety_layout.addWidget(notice_label)
        
        structure_label = QLabel("Directory structure is ALWAYS preserved")
        structure_label.setStyleSheet("color: #4CAF50; font-weight: bold; font-size: 12px; margin: 5px 0;")
        safety_layout.addWidget(structure_label)
        
        conflict_label = QLabel("File conflicts are handled with user confirmation")
        conflict_label.setStyleSheet("color: #FF9800; font-weight: bold; font-size: 12px; margin: 5px 0;")
        safety_layout.addWidget(conflict_label)
        
        layout.addWidget(safety_group)
        
        # Progress section
        progress_group = QGroupBox("Processing Progress")
        progress_layout = QVBoxLayout(progress_group)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        progress_layout.addWidget(self.progress_bar)
        
        self.progress_label = QLabel("Ready to start processing...")
        progress_layout.addWidget(self.progress_label)
        
        self.file_counter_label = QLabel("")
        progress_layout.addWidget(self.file_counter_label)
        
        layout.addWidget(progress_group)
        
        # Connect signals
        self.start_btn.clicked.connect(self.start_processing.emit)
        self.stop_btn.clicked.connect(self.stop_processing.emit)
    
    def _browse_output_directory(self):
        """Browse for output directory"""
        directory = QFileDialog.getExistingDirectory(
            self, 
            "Select Output Directory", 
            self.output_dir_edit.text() or str(Path.cwd()), 
            QFileDialog.ShowDirsOnly
        )
        
        if directory:
            self.output_dir_edit.setText(directory)
    
    def set_processing_state(self, is_processing: bool):
        """Update UI based on processing state"""
        self._is_processing = is_processing
        self.start_btn.setEnabled(not is_processing)
        self.stop_btn.setEnabled(is_processing)
        
        if is_processing:
            self.progress_bar.setVisible(True)
            self.progress_label.setText("Processing...")
        else:
            self.progress_bar.setVisible(False)
            self.progress_label.setText("Ready to start processing...")
            self.file_counter_label.setText("")
    
    def update_progress(self, current: int, total: int, current_file: str = ""):
        """Update progress information"""
        if total > 0:
            progress_percent = int((current / total) * 100)
            self.progress_bar.setValue(progress_percent)
            
            if current_file:
                self.progress_label.setText(f"Processing: {current_file}")
            
            self.file_counter_label.setText(f"Files: {current}/{total}")
    
    def get_output_options(self) -> Dict[str, any]:
        """Get current output options (always uses safe separate output)"""
        output_dir = self.output_dir_edit.text().strip()
        return {
            'output_directory': output_dir if output_dir else None
        }


class ResultsWidget(QWidget):
    """
    Widget for displaying processing results and summary
    """
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
    
    def _setup_ui(self):
        """Set up the results interface"""
        layout = QVBoxLayout(self)
        
        # Results text area
        self.results_text = QTextEdit()
        self.results_text.setReadOnly(True)
        self.results_text.setFont(QFont("Consolas", 9))
        layout.addWidget(self.results_text)
        
        # Clear button
        button_layout = QHBoxLayout()
        self.clear_btn = QPushButton("Clear Results")
        button_layout.addWidget(self.clear_btn)
        button_layout.addStretch()
        layout.addLayout(button_layout)
        
        self.clear_btn.clicked.connect(self.results_text.clear)
    
    def add_result(self, message: str):
        """Add a result message"""
        timestamp = time.strftime("%H:%M:%S")
        self.results_text.append(f"[{timestamp}] {message}")
        
        # Auto-scroll to bottom
        scrollbar = self.results_text.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
    
    def show_summary(self, statistics: Dict[str, any]):
        """Show processing summary"""
        self.add_result("=" * 60)
        self.add_result("PROCESSING SUMMARY")
        self.add_result("=" * 60)
        
        self.add_result(f"Total files: {statistics.get('total_files', 0)}")
        self.add_result(f"Successfully processed: {statistics.get('processed_files', 0)}")
        # Count total warnings
        total_warnings = 0
        for file_result in statistics.get('file_results', []):
            result = file_result.get('result', {})
            warnings = result.get('warnings', [])
            total_warnings += len(warnings)
        
        self.add_result(f"Warnings: {total_warnings}")
        self.add_result(f"Failed: {statistics.get('failed_files', 0)}")
        self.add_result(f"Skipped: {statistics.get('skipped_files', 0)}")
        self.add_result(f"Total lines processed: {statistics.get('total_lines_processed', 0)}")
        self.add_result(f"Total lines modified: {statistics.get('total_lines_modified', 0)}")
        
        processing_time = statistics.get('processing_time', 0)
        self.add_result(f"Processing time: {processing_time:.2f} seconds")
        
        
        if statistics.get('errors'):
            self.add_result("\nErrors:")
            for error in statistics['errors']:
                self.add_result(f"  • {error}")


class MainWindow(QMainWindow):
    """
    Main application window integrating all components
    """
    
    def __init__(self):
        super().__init__()
        
        # Initialize components
        self.config_manager = ConfigManager()
        self.worker_thread = MaskingWorkerThread()
        self.masking_logic = None
        
        self._setup_ui()
        self._setup_menu()
        self._connect_signals()
        self._load_initial_config()
        
        # Set window properties
        self.setWindowTitle(AppInfo.get_window_title())
        self.setMinimumSize(AppInfo.MIN_WINDOW_WIDTH, AppInfo.MIN_WINDOW_HEIGHT)
        self.resize(AppInfo.DEFAULT_WINDOW_WIDTH, AppInfo.DEFAULT_WINDOW_HEIGHT)
    
    def _setup_ui(self):
        """Set up the main user interface"""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QHBoxLayout(central_widget)
        
        # Create main splitter
        main_splitter = QSplitter(Qt.Horizontal)
        main_layout.addWidget(main_splitter)
        
        # Left panel (file selection and rules)
        left_panel = self._create_left_panel()
        main_splitter.addWidget(left_panel)
        
        # Right panel (processing control and results)
        right_panel = self._create_right_panel()
        main_splitter.addWidget(right_panel)
        
        # Set splitter proportions
        main_splitter.setSizes([600, 600])
        
        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready")
    
    def _create_left_panel(self) -> QWidget:
        """Create left panel with file selection and rules"""
        splitter = QSplitter(Qt.Vertical)
        
        # File selector
        self.file_selector = FileSelector()
        splitter.addWidget(self.file_selector)
        
        # Rules editor
        self.rules_editor = RulesEditor()
        splitter.addWidget(self.rules_editor)
        
        # Set initial sizes
        splitter.setSizes([300, 400])
        
        return splitter
    
    def _create_right_panel(self) -> QWidget:
        """Create right panel with processing control and results"""
        splitter = QSplitter(Qt.Vertical)
        
        # Processing control
        self.processing_control = ProcessingControlWidget()
        splitter.addWidget(self.processing_control)
        
        # Results display
        self.results_widget = ResultsWidget()
        splitter.addWidget(self.results_widget)
        
        # Set initial sizes
        splitter.setSizes([300, 400])
        
        return splitter
    
    def _setup_menu(self):
        """Set up the application menu bar"""
        menubar = self.menuBar()
        
        # File menu
        file_menu = menubar.addMenu('File')
        
        # Load config action
        load_config_action = QAction('Load Configuration...', self)
        load_config_action.setShortcut('Ctrl+O')
        load_config_action.triggered.connect(self._load_config_file)
        file_menu.addAction(load_config_action)
        
        # Save config action (to default location)
        save_action = QAction('Save Configuration', self)
        save_action.setShortcut('Ctrl+S')
        save_action.triggered.connect(self._save_config)
        file_menu.addAction(save_action)
        
        # Export config action (to external file)
        export_config_action = QAction('Export Configuration As...', self)
        export_config_action.setShortcut('Ctrl+Shift+S')
        export_config_action.triggered.connect(self._export_config_file)
        file_menu.addAction(export_config_action)
        
        file_menu.addSeparator()
        
        # Exit action
        exit_action = QAction('Exit', self)
        exit_action.setShortcut('Ctrl+Q')
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # Help menu
        help_menu = menubar.addMenu('Help')
        
        # About action
        about_action = QAction('About', self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)
    
    def _connect_signals(self):
        """Connect all widget signals"""
        # File selection changes
        self.file_selector.selection_changed.connect(self._on_file_selection_changed)
        
        # Rules editor changes
        self.rules_editor.rules_updated.connect(self._on_rules_updated)
        self.rules_editor.top_module_changed.connect(self._on_top_module_changed)
        self.rules_editor.delimiter_changed.connect(self._on_delimiter_changed)
        self.rules_editor.flattening_changed.connect(self._on_flattening_changed)
        self.rules_editor.load_config_requested.connect(self._load_config_file)
        self.rules_editor.save_config_requested.connect(self._save_config)
        
        # Processing control
        self.processing_control.start_processing.connect(self._start_processing)
        self.processing_control.stop_processing.connect(self._stop_processing)
        
        # Preview button
        self.processing_control.preview_btn.clicked.connect(self._show_preview_window)
        
        # Worker thread signals
        self.worker_thread.progress_updated.connect(self._on_progress_updated)
        self.worker_thread.file_processed.connect(self._on_file_processed)
        self.worker_thread.task_completed.connect(self._on_task_completed)
        self.worker_thread.error_occurred.connect(self._on_error_occurred)
    
    def _load_initial_config(self):
        """Load initial configuration from config manager"""
        # Temporarily disconnect signals to avoid excessive saves during initialization
        self.rules_editor.top_module_changed.disconnect()
        self.rules_editor.rules_updated.disconnect()
        self.rules_editor.delimiter_changed.disconnect()
        self.rules_editor.flattening_changed.disconnect()
        
        try:
            # Load top module name
            self.rules_editor.set_top_module_name(self.config_manager.top_module_name)
            
            # Load hierarchy delimiter
            self.rules_editor.set_hierarchy_delimiter(self.config_manager.hierarchy_delimiter)
            
            # Load flattening masking option
            self.rules_editor.set_mask_flattening(self.config_manager.mask_flattening)
            
            # Load masking rules
            self.rules_editor.set_rules(self.config_manager.get_masking_rules())
        finally:
            # Reconnect signals
            self.rules_editor.top_module_changed.connect(self._on_top_module_changed)
            self.rules_editor.delimiter_changed.connect(self._on_delimiter_changed)
            self.rules_editor.flattening_changed.connect(self._on_flattening_changed)
            self.rules_editor.rules_updated.connect(self._on_rules_updated)
    
    def _on_file_selection_changed(self, selected_files: List[str]):
        """Handle file selection changes"""
        count = len(selected_files)
        if count == 0:
            self.status_bar.showMessage("No files selected")
        elif count == 1:
            self.status_bar.showMessage("1 file selected")
        else:
            self.status_bar.showMessage(f"{count} files selected")
    
    def _on_rules_updated(self, rules: List[Dict[str, str]]):
        """Handle rules updates (in memory only - no auto save)
        
        Rules are applied in the order they appear in the list.
        Use Move Up/Down buttons in the Rules Editor to reorder rules.
        """
        # Update config manager in memory only, preserving rule order
        self.config_manager.set_masking_rules(rules)
    
    def _on_top_module_changed(self, top_module_name: str):
        """Handle top module name changes (in memory only - no auto save)"""
        self.config_manager.top_module_name = top_module_name
    
    def _on_delimiter_changed(self, delimiter: str):
        """Handle hierarchy delimiter changes (in memory only - no auto save)"""
        self.config_manager.hierarchy_delimiter = delimiter
    
    def _on_flattening_changed(self, enabled: bool):
        """Handle flattening masking option changes (in memory only - no auto save)"""
        self.config_manager.mask_flattening = enabled
    
    def _show_preview_window(self):
        """Show the preview window"""
        try:
            # Get selected files list
            selected_files = self.file_selector.get_selected_files()
            
            if not selected_files:
                QMessageBox.warning(
                    self, 
                    "File Selection Required", 
                    "Please select files first to preview masking results."
                )
                return
            
            # Create and show Preview window
            preview_window = PreviewWindow(
                config_manager=self.config_manager,
                selected_files=selected_files,
                parent=self
            )
            
            # Show as non-modal window (main window remains usable)
            preview_window.show()
            
        except Exception as e:
            QMessageBox.critical(
                self,
                "Preview Error", 
                f"Failed to open preview window:\n{str(e)}"
            )
    
    def _start_processing(self):
        """Start the masking process"""
        try:
            # Validate configuration
            is_valid, errors = self.rules_editor.validate_configuration()
            if not is_valid:
                error_message = "Please fix the following errors:\n\n" + "\n".join(errors)
                show_scrollable_message(self, "Configuration Error", error_message, "warning")
                return
            
            # Get selected files
            selected_files = self.file_selector.get_selected_files()
            if not selected_files:
                QMessageBox.warning(self, "No Files Selected", "Please select files to process.")
                return
                
        except Exception as e:
            QMessageBox.critical(
                self,
                "File Selection Error", 
                f"Failed to get selected files:\n{str(e)}\n\nPlease select files first."
            )
            return
        
        # Validate selected files
        valid_files, invalid_files = validate_file_list(selected_files)
        if invalid_files:
            message = "The following files are invalid:\n\n" + "\n".join(invalid_files)
            if valid_files:
                message += f"\n\nContinue with {len(valid_files)} valid files?"
                reply = show_scrollable_question(self, "Invalid Files", message)
                if reply != QDialog.Accepted:
                    return
                selected_files = valid_files
            else:
                show_scrollable_message(self, "Invalid Files", message, "warning")
                return
        
        # Get output options
        output_options = self.processing_control.get_output_options()
        
        # Prepare safe output structure and check for conflicts
        try:
            output_dir, file_mappings, conflicts = prepare_safe_output_structure(
                selected_files, 
                output_options.get('output_directory')
            )
        except Exception as e:
            QMessageBox.critical(self, "Output Error", f"Failed to prepare output directory:\n{str(e)}")
            return
        
        # Handle file conflicts if any
        if conflicts:
            resolution = FileConflictDialog.show_conflict_dialog(conflicts, self)
            
            if resolution == FileConflictDialog.CANCEL:
                return
            elif resolution == FileConflictDialog.OVERWRITE_ALL:
                overwrite_all = True
                skip_all = False
            elif resolution == FileConflictDialog.SKIP_ALL:
                overwrite_all = False
                skip_all = True
            else:
                return  # Should not happen
        else:
            overwrite_all = False
            skip_all = False
        
        # Show processing estimation
        estimation = estimate_processing_time(selected_files)
        estimated_time = estimation['estimated_time_seconds']
        message = f"Ready to process {len(selected_files)} files.\n"
        message += f"Output directory: {output_dir}\n"
        message += f"Estimated processing time: {estimated_time:.1f} seconds\n"
        if estimation['large_files']:
            message += f"Warning: {len(estimation['large_files'])} large files detected.\n"
        if conflicts:
            message += f"Note: {len(conflicts)} file conflicts will be handled as configured.\n"
        message += "\nProceed with processing?"
        
        reply = QMessageBox.question(self, "Start Processing", message, 
                                   QMessageBox.Yes | QMessageBox.No)
        if reply != QMessageBox.Yes:
            return
        
        # Configure worker thread
        self.worker_thread.configure_task(
            file_paths=selected_files,
            top_module_name=self.rules_editor.get_top_module_name(),
            masking_rules=self.rules_editor.get_rules(),
            hierarchy_delimiter=self.rules_editor.get_hierarchy_delimiter(),
            mask_flattening=self.rules_editor.get_mask_flattening(),
            output_directory=output_options.get('output_directory')
        )
        
        # Set conflict resolution strategy
        if conflicts:
            self.worker_thread.set_conflict_resolution(
                overwrite_all=overwrite_all,
                skip_all=skip_all
            )
        
        # Update UI state
        self.processing_control.set_processing_state(True)
        self.results_widget.add_result(f"Starting processing of {len(selected_files)} files...")
        
        # Start processing
        self.worker_thread.start()
    
    def _stop_processing(self):
        """Stop the masking process"""
        if self.worker_thread.isRunning():
            self.worker_thread.stop_processing()
            self.results_widget.add_result("Stopping processing...")
    
    def _on_progress_updated(self, current: int, total: int, current_file: str):
        """Handle progress updates"""
        self.processing_control.update_progress(current, total, current_file)
    
    def _on_file_processed(self, file_path: str, result: Dict[str, any]):
        """Handle individual file processing completion"""
        if result.get('success'):
            if result.get('skipped'):
                self.results_widget.add_result(f"Skipped: {file_path} - {result.get('reason', 'Unknown')}")
            else:
                lines_modified = result.get('modified_lines', 0)
                message = f"Processed: {file_path} ({lines_modified} lines modified)"
                
                # Add warning information if present
                warnings = result.get('warnings', [])
                if warnings:
                    warning_count = len(warnings)
                    message += f" - {warning_count} encoding warnings"
                
                self.results_widget.add_result(message)
                
                # Show detailed warnings if any
                if warnings:
                    for warning in warnings[:3]:  # Show first 3 warnings
                        self.results_widget.add_result(f"  - Line {warning['line']}: {warning['message']}")
                    if len(warnings) > 3:
                        self.results_widget.add_result(f"  ... and {len(warnings) - 3} more encoding warnings")
        else:
            error = result.get('error', 'Unknown error')
            self.results_widget.add_result(f"Failed: {file_path} - {error}")
    
    def _on_task_completed(self, statistics: Dict[str, any]):
        """Handle task completion"""
        self.processing_control.set_processing_state(False)
        self.results_widget.show_summary(statistics)
        
        # Show completion message
        processed = statistics.get('processed_files', 0)
        failed = statistics.get('failed_files', 0)
        
        if failed == 0:
            QMessageBox.information(self, "Processing Complete", 
                                  f"Successfully processed {processed} files.")
        else:
            QMessageBox.warning(self, "Processing Complete", 
                              f"Processed {processed} files with {failed} failures.\n"
                              "Check results for details.")
    
    def _on_error_occurred(self, error_message: str):
        """Handle processing errors"""
        self.processing_control.set_processing_state(False)
        self.results_widget.add_result(f"Error: {error_message}")
        QMessageBox.critical(self, "Processing Error", error_message)
    
    def _load_config_file(self):
        """Load configuration from file"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, 
            "Load Configuration", 
            "", 
            "JSON files (*.json);;YAML files (*.yaml *.yml);;All files (*.*)"
        )
        
        if file_path:
            if self.config_manager.load_config_from_file(file_path):
                # Reload UI with new config
                self._load_initial_config()
                QMessageBox.information(self, "Configuration Loaded", 
                                      f"Configuration loaded from {file_path}")
            else:
                QMessageBox.warning(self, "Load Error", 
                                  f"Failed to load configuration from {file_path}")
    
    def _save_config(self):
        """Save current configuration to default location"""
        self.config_manager.save_config()
        QMessageBox.information(self, "Configuration Saved", 
                              "Configuration saved successfully!")
    
    def _export_config_file(self):
        """Export configuration to external file"""
        file_path, selected_filter = QFileDialog.getSaveFileName(
            self, 
            "Export Configuration", 
            "masking_config.json", 
            "JSON files (*.json);;YAML files (*.yaml)"
        )
        
        if file_path:
            # Determine format from filter
            format_type = 'yaml' if 'yaml' in selected_filter.lower() else 'json'
            
            if self.config_manager.export_config(file_path, format_type):
                QMessageBox.information(self, "Configuration Exported", 
                                      f"Configuration exported to {file_path}")
            else:
                QMessageBox.warning(self, "Export Error", 
                                  f"Failed to export configuration to {file_path}")
    
    def _show_about(self):
        """Show about dialog"""
        QMessageBox.about(self, f"About {AppInfo.APP_NAME}", AppInfo.get_about_text())
    
    def closeEvent(self, event):
        """Handle application close event"""
        if self.worker_thread.isRunning():
            reply = QMessageBox.question(self, "Exit Application", 
                                       "Processing is currently running. Stop and exit?",
                                       QMessageBox.Yes | QMessageBox.No)
            if reply == QMessageBox.Yes:
                self.worker_thread.stop_processing()
                self.worker_thread.wait()  # Wait for thread to finish
            else:
                event.ignore()
                return
        
        event.accept()


# For testing purposes
if __name__ == "__main__":
    import sys
    from PyQt5.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    
    # Set application properties
    app.setApplicationName("Log Masking Tool")
    app.setApplicationVersion("1.0")
    app.setOrganizationName("YourCompany")
    
    # Create and show main window
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec_())