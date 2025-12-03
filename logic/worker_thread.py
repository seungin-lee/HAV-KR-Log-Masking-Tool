"""
Worker Thread for Log Masking GUI Tool

This module provides asynchronous file processing capabilities using PyQt's QThread
to maintain GUI responsiveness during large file operations.
"""

from PyQt5.QtCore import QThread, pyqtSignal, QObject
from typing import List, Dict, Optional
import time
from pathlib import Path

from .masking_logic import MaskingLogic
from .file_structure_manager import FileStructureManager


class MaskingWorkerThread(QThread):
    """
    Background worker thread for processing files with masking logic
    
    Emits progress signals to keep the GUI updated during processing
    """
    
    # Signals for communication with main thread
    progress_updated = pyqtSignal(int, int, str)  # (current_file_index, total_files, current_file_name)
    file_processed = pyqtSignal(str, dict)  # (file_path, processing_result)
    task_completed = pyqtSignal(dict)  # (batch_statistics)
    error_occurred = pyqtSignal(str)  # (error_message)
    
    def __init__(self, parent: QObject = None):
        """
        Initialize the worker thread
        
        Args:
            parent: Parent QObject (typically the main window)
        """
        super().__init__(parent)
        
        # Task configuration
        self.file_paths = []
        self.top_module_name = ""
        self.hierarchy_delimiter = "."  # Default to dot delimiter
        self.mask_flattening = False     # Enable flattening masking
        self.masking_rules = []
        self.output_directory = None
        self.overwrite_conflicts = False  # Whether to overwrite conflicting files
        self.skip_conflicts = False      # Whether to skip conflicting files
        self.overwrite_all = False       # Apply overwrite to all conflicts
        self.skip_all = False           # Apply skip to all conflicts
        
        # File structure management (always preserve structure)
        self.structure_manager = FileStructureManager()
        self.file_mappings = {}  # input -> output path mappings
        self.conflict_files = []  # Files that have conflicts
        
        # Control flags
        self._is_running = False
        self._should_stop = False
    
    def configure_task(self, file_paths: List[str], top_module_name: str, 
                      masking_rules: List[Dict[str, str]], 
                      hierarchy_delimiter: str = ".",
                      mask_flattening: bool = False,
                      output_directory: str = None) -> None:
        """
        Configure the masking task parameters (always uses safe separate output)
        
        Args:
            file_paths: List of file paths to process
            top_module_name: Top module name for hierarchy masking
            masking_rules: List of custom masking rules
            hierarchy_delimiter: Hierarchy path delimiter ('.' or '/')
            mask_flattening: Enable flattening masking for compiler-flattened paths
            output_directory: User-specified output directory (None for default)
        """
        self.file_paths = file_paths[:]  # Copy the list
        self.top_module_name = top_module_name
        self.hierarchy_delimiter = hierarchy_delimiter
        self.mask_flattening = mask_flattening
        self.masking_rules = masking_rules[:]  # Copy the list
        self._should_stop = False
        
        # Always determine safe output directory (never modify originals)
        self.output_directory = self.structure_manager.determine_output_directory(output_directory)
        
        # Always prepare file mappings with structure preservation
        self.file_mappings = self.structure_manager.prepare_file_mappings(
            file_paths, self.output_directory
        )
        
        # Check for file conflicts
        self.conflict_files = self.structure_manager.check_file_conflicts(self.file_mappings)
    
    def stop_processing(self) -> None:
        """
        Request the worker thread to stop processing
        """
        self._should_stop = True
    
    def is_running(self) -> bool:
        """
        Check if the worker is currently processing
        
        Returns:
            bool: True if processing is active, False otherwise
        """
        return self._is_running
    
    def set_conflict_resolution(self, overwrite_all: bool = False, skip_all: bool = False) -> None:
        """
        Set how to handle file conflicts
        
        Args:
            overwrite_all: If True, overwrite all conflicting files
            skip_all: If True, skip all conflicting files
        """
        self.overwrite_all = overwrite_all
        self.skip_all = skip_all
    
    def get_conflicts(self) -> List[str]:
        """
        Get list of files that have conflicts
        
        Returns:
            List[str]: List of conflicting output file paths
        """
        return self.conflict_files[:]
    
    def run(self) -> None:
        """
        Main thread execution method - processes all configured files
        """
        if not self.file_paths:
            self.error_occurred.emit("No files to process")
            return
        
        if not self.top_module_name:
            self.error_occurred.emit("Top module name is required")
            return
        
        self._is_running = True
        
        try:
            # Initialize masking logic
            masking_logic = MaskingLogic(self.top_module_name, self.masking_rules, self.hierarchy_delimiter, self.mask_flattening)
            
            # Validate configuration
            is_valid, errors = masking_logic.validate_configuration()
            if not is_valid:
                self.error_occurred.emit(f"Configuration errors: {'; '.join(errors)}")
                return
            
            # Batch processing statistics
            batch_stats = {
                'total_files': len(self.file_paths),
                'processed_files': 0,
                'failed_files': 0,
                'total_lines_processed': 0,
                'total_lines_modified': 0,
                'skipped_files': 0,
                'file_results': [],
                'errors': [],
                'start_time': time.time(),
                'end_time': None
            }
            
            # Process each file
            for i, file_path in enumerate(self.file_paths):
                # Check if stop was requested
                if self._should_stop:
                    batch_stats['errors'].append("Processing stopped by user")
                    break
                
                # Update progress
                file_name = Path(file_path).name
                self.progress_updated.emit(i, len(self.file_paths), file_name)
                
                try:
                    # Determine output path
                    output_path = self._determine_output_path(file_path)
                    
                    # Check if we should skip this file
                    if self._should_skip_file(output_path):
                        batch_stats['skipped_files'] += 1
                        result = {
                            'success': True,
                            'skipped': True,
                            'reason': 'File skipped due to conflict resolution'
                        }
                    else:
                        # Process the file safely (never modify originals)
                        result = self._process_file_safely(masking_logic, file_path, output_path)
                    
                    # Update statistics
                    if result.get('success', False):
                        if not result.get('skipped', False):
                            batch_stats['processed_files'] += 1
                            batch_stats['total_lines_processed'] += result.get('processed_lines', 0)
                            batch_stats['total_lines_modified'] += result.get('modified_lines', 0)
                    else:
                        batch_stats['failed_files'] += 1
                        batch_stats['errors'].append(f"{file_path}: {result.get('error', 'Unknown error')}")
                    
                    # Store detailed result
                    batch_stats['file_results'].append({
                        'input_file': file_path,
                        'output_file': output_path,
                        'result': result
                    })
                    
                    # Emit file processed signal
                    self.file_processed.emit(file_path, result)
                    
                except Exception as e:
                    error_msg = f"Error processing {file_path}: {str(e)}"
                    batch_stats['failed_files'] += 1
                    batch_stats['errors'].append(error_msg)
                    
                    # Emit error for this file
                    result = {'success': False, 'error': str(e)}
                    self.file_processed.emit(file_path, result)
                
                # Small delay to prevent GUI freezing
                self.msleep(10)
            
            # Final progress update
            self.progress_updated.emit(len(self.file_paths), len(self.file_paths), "Completed")
            
            # Finalize statistics
            batch_stats['end_time'] = time.time()
            batch_stats['processing_time'] = batch_stats['end_time'] - batch_stats['start_time']
            
            # Emit completion signal
            self.task_completed.emit(batch_stats)
            
        except Exception as e:
            self.error_occurred.emit(f"Critical error during processing: {str(e)}")
        
        finally:
            self._is_running = False
    
    def _determine_output_path(self, input_file_path: str) -> str:
        """
        Determine the output file path (always uses safe separate output)
        
        Args:
            input_file_path: Path to the input file
            
        Returns:
            str: Output file path (never same as input to protect originals)
        """
        # Always use separate output directory (never modify originals)
        if input_file_path in self.file_mappings:
            return self.file_mappings[input_file_path]
        else:
            # Fallback: generate path on the fly
            return self.structure_manager.generate_output_path(
                input_file_path, self.output_directory
            )
    
    def _should_skip_file(self, output_path: str) -> bool:
        """
        Check if a file should be skipped based on conflict resolution settings
        
        Args:
            output_path: Path where the output would be written
            
        Returns:
            bool: True if file should be skipped
        """
        if Path(output_path).exists():
            # File exists - check resolution strategy
            if self.skip_all:
                return True
            elif self.overwrite_all:
                return False
            elif output_path in self.conflict_files:
                # Individual conflict - should have been resolved by user
                return not self.overwrite_conflicts
        
        return False
    
    def _process_file_safely(self, masking_logic, input_path: str, output_path: str) -> dict:
        """
        Process a single file using safe atomic writing
        
        Args:
            masking_logic: MaskingLogic instance
            input_path: Input file path
            output_path: Output file path
            
        Returns:
            dict: Processing result
        """
        try:
            # Read and process file content
            result = masking_logic.process_file_content(input_path)
            
            if result.get('success', False):
                # Write safely using FileStructureManager
                write_success = self.structure_manager.safe_write_file(
                    result.get('content', ''),
                    output_path,
                    overwrite=self.overwrite_all or (output_path not in self.conflict_files)
                )
                
                if write_success:
                    result['output_path'] = output_path
                else:
                    result['success'] = False
                    result['error'] = f"Failed to write output file: {output_path}"
            
            return result
            
        except Exception as e:
            return {
                'success': False,
                'error': f"Failed to process file safely: {str(e)}",
                'processed_lines': 0,
                'modified_lines': 0
            }


class ProgressReporter(QObject):
    """
    Helper class for reporting progress from non-QThread contexts
    """
    
    progress_updated = pyqtSignal(str, int, int)  # (message, current, total)
    
    def __init__(self, parent: QObject = None):
        super().__init__(parent)
        self.current_operation = ""
    
    def report_progress(self, message: str, current: int, total: int) -> None:
        """
        Report progress update
        
        Args:
            message: Progress message
            current: Current progress value
            total: Total progress value
        """
        self.current_operation = message
        self.progress_updated.emit(message, current, total)


# Utility functions for thread management
def validate_file_list(file_paths: List[str]) -> tuple[List[str], List[str]]:
    """
    Validate a list of file paths and return valid/invalid files
    
    Args:
        file_paths: List of file paths to validate
        
    Returns:
        Tuple of (valid_files, invalid_files_with_reasons)
    """
    valid_files = []
    invalid_files = []
    
    for file_path in file_paths:
        try:
            path = Path(file_path)
            
            if not path.exists():
                invalid_files.append(f"{file_path}: File does not exist")
            elif not path.is_file():
                invalid_files.append(f"{file_path}: Not a regular file")
            elif not path.stat().st_size:
                # Empty files are allowed - just add to valid files
                valid_files.append(file_path)
            else:
                # Try to read a small portion to check if it's accessible
                try:
                    with open(path, 'r', encoding='utf-8') as f:
                        f.read(100)  # Read first 100 characters
                    valid_files.append(file_path)
                except UnicodeDecodeError:
                    invalid_files.append(f"{file_path}: File is not UTF-8 encoded text")
                except PermissionError:
                    invalid_files.append(f"{file_path}: Permission denied")
                except Exception as e:
                    invalid_files.append(f"{file_path}: {str(e)}")
        
        except Exception as e:
            invalid_files.append(f"{file_path}: {str(e)}")
    
    return valid_files, invalid_files


def estimate_processing_time(file_paths: List[str]) -> Dict[str, any]:
    """
    Estimate processing time based on file sizes
    
    Args:
        file_paths: List of file paths to analyze
        
    Returns:
        Dictionary with estimation details
    """
    estimation = {
        'total_files': len(file_paths),
        'total_size_bytes': 0,
        'estimated_time_seconds': 0,
        'large_files': [],  # Files > 10MB
        'processing_rate_mb_per_second': 5.0  # Estimated processing rate
    }
    
    for file_path in file_paths:
        try:
            path = Path(file_path)
            if path.exists():
                size = path.stat().st_size
                estimation['total_size_bytes'] += size
                
                # Flag large files (> 10MB)
                if size > 10 * 1024 * 1024:
                    estimation['large_files'].append({
                        'path': file_path,
                        'size_mb': size / (1024 * 1024)
                    })
        except:
            pass  # Skip files that can't be accessed
    
    # Estimate processing time (very rough)
    total_mb = estimation['total_size_bytes'] / (1024 * 1024)
    estimation['estimated_time_seconds'] = total_mb / estimation['processing_rate_mb_per_second']
    
    return estimation


# For testing purposes
if __name__ == "__main__":
    import sys
    from PyQt5.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    
    # Test file validation
    test_files = [__file__, "nonexistent.txt"]
    valid, invalid = validate_file_list(test_files)
    print(f"Valid files: {valid}")
    print(f"Invalid files: {invalid}")
    
    # Test estimation
    estimation = estimate_processing_time(valid)
    print(f"Estimation: {estimation}")
    
    app.quit()