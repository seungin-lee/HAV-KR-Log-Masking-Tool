"""
Core Masking Logic for Log Masking GUI Tool

This module implements the core masking algorithms for:
1. SoC Hierarchy Path masking (preserving Top and Leaf, masking middle elements)
2. General regex-based rule application
3. File processing logic
"""

import re
import os
from typing import List, Dict, Optional, Tuple
from pathlib import Path
import tempfile
import shutil


class MaskingLogic:
    """
    Core masking logic implementation for SoC hierarchy paths and custom rules
    """
    
    def __init__(self, top_module_name: str, masking_rules: List[Dict[str, str]], hierarchy_delimiter: str = '.', mask_flattening: bool = False):
        """
        Initialize MaskingLogic with configuration
        
        Args:
            top_module_name: Top module name for hierarchy path masking
            masking_rules: List of custom masking rules with 'pattern' and 'replacement' keys
            hierarchy_delimiter: Delimiter for hierarchy paths ('.' or '/')
            mask_flattening: Enable flattening masking for compiler-flattened hierarchy paths
        """
        self.top_module_name = top_module_name
        self.masking_rules = masking_rules
        self.hierarchy_delimiter = hierarchy_delimiter
        self.mask_flattening = mask_flattening
        
        # Compile regex patterns for efficiency
        self._compile_patterns()
    
    def _compile_patterns(self) -> None:
        """
        Pre-compile regex patterns for better performance
        """
        # Pattern for detecting SoC hierarchy paths with dynamic delimiter
        # Supports both '.' and '/' delimiters
        # Supports module indices like [0], [1] and signal bit ranges like [7:0], [15]
        # When mask_flattening is enabled, also supports flattened module names like tb_dut_a_b_c
        escaped_top = re.escape(self.top_module_name)
        escaped_delimiter = re.escape(self.hierarchy_delimiter)
        
        # Pattern matches: 
        # - Module names with optional indices: cpu, port[0], memory[1]
        # - Signal names with optional bit ranges: data[7:0], addr[15], clk
        # - Flattened module names: tb_dut_a_b_c (when mask_flattening is enabled)
        module_element = r'[a-zA-Z_][a-zA-Z0-9_]*(?:\[[0-9]+\])?'  # module with optional index
        signal_element = r'[a-zA-Z_][a-zA-Z0-9_]*(?:\[(?:[0-9]+(?::[0-9]+)?|[0-9]+)\])?'  # signal with optional bit range
        
        # Top module can be either exact name or name with flattening suffix
        if self.mask_flattening:
            # Allow top module to have additional characters (flattening)
            top_module_pattern = rf'{escaped_top}[a-zA-Z0-9_]*'
        else:
            # Exact top module name only
            top_module_pattern = escaped_top
        
        self.hierarchy_pattern = re.compile(
            rf'\b{top_module_pattern}{escaped_delimiter}(?:{module_element}{escaped_delimiter})+{signal_element}\b'
        )
        
        # Compile custom rule patterns
        self.compiled_rules = []
        for rule in self.masking_rules:
            try:
                pattern = re.compile(rule['pattern'])
                self.compiled_rules.append({
                    'pattern': pattern,
                    'replacement': rule['replacement'],
                    'original_pattern': rule['pattern']
                })
            except re.error as e:
                print(f"Invalid regex pattern '{rule['pattern']}': {e}")
    
    def mask_hierarchy_path(self, line: str) -> str:
        """
        Mask SoC hierarchy paths in a line
        
        Preserves Top module and Leaf signal names, masks middle path elements.
        Handles module indices (port[0]) and signal bit ranges (data[7:0]) correctly.
        
        When mask_flattening is enabled, also handles compiler-flattened paths:
        - tb_dut_a_b_c.d.e -> tb_dut<FLATTENING>.*.e
        
        Examples:
        - Dot delimiter: hdl_top.cpu.alu.adder_unit.sum_result[31:0] -> hdl_top.*.*.*.sum_result[31:0]
        - Generate modules: tb_dut.port[0].segment.address_signal -> tb_dut.*.*.address_signal
        - Slash delimiter: hdl_top/memory[0]/controller/addr_bus[15:0] -> hdl_top/*/*/addr_bus[15:0]
        - Flattened path: tb_dut_a_b_c.d.e -> tb_dut<FLATTENING>.*.e (when mask_flattening=True)
        
        Args:
            line: Input line to process
            
        Returns:
            Line with hierarchy paths masked
        """
        result = line
        delimiter = self.hierarchy_delimiter
        
        # Mask hierarchy paths (with or without flattening)
        def mask_path(match):
            full_path = match.group(0)
            path_elements = full_path.split(delimiter)
            
            if len(path_elements) < 3:
                # If less than 3 elements (top.signal), return as-is
                return full_path
            
            # First element should be top module (or top module with flattening)
            first_element = path_elements[0]
            leaf = path_elements[-1]  # Always preserve leaf signal (with bit ranges)
            middle_count = len(path_elements) - 2
            
            # Check if first element has flattening (starts with top module but has extra text)
            if self.mask_flattening and first_element.startswith(self.top_module_name) and len(first_element) > len(self.top_module_name):
                # This is a flattened path like "tb_dut_a_b_c"
                # Replace with "tb_dut<FLATTENING>"
                top = f"{self.top_module_name}<FLATTENING>"
            else:
                # Normal top module
                top = first_element
            
            # Create masked middle elements - all middle modules become '*'
            masked_middle = ['*'] * middle_count
            
            # Reconstruct path with same delimiter
            masked_path = delimiter.join([top] + masked_middle + [leaf])
            return masked_path
        
        result = self.hierarchy_pattern.sub(mask_path, result)
        return result
    
    def apply_regex_rules(self, line: str) -> str:
        """
        Apply custom masking rules to a line
        
        Args:
            line: Input line to process
            
        Returns:
            Line with custom rules applied
        """
        result = line
        
        for rule in self.compiled_rules:
            try:
                result = rule['pattern'].sub(rule['replacement'], result)
            except Exception as e:
                print(f"Error applying rule '{rule['original_pattern']}': {e}")
        
        return result
    
    def process_line(self, line: str) -> Tuple[str, bool]:
        """
        Process a single line with all masking rules
        
        Hierarchy path masking is applied first, then custom rules
        
        Args:
            line: Input line to process
            
        Returns:
            Tuple of (processed_line, was_modified)
        """
        original_line = line
        
        # Apply hierarchy path masking first
        line = self.mask_hierarchy_path(line)
        
        # Apply custom rules
        line = self.apply_regex_rules(line)
        
        return line, line != original_line
    
    def process_file(self, input_path: str, output_path: str = None, 
                    backup_original: bool = True) -> Dict[str, any]:
        """
        Process a single file with masking logic
        
        Args:
            input_path: Path to input file
            output_path: Path to output file (if None, overwrites original)
            backup_original: Whether to create backup of original file
            
        Returns:
            Dictionary with processing statistics:
            - 'processed_lines': int
            - 'modified_lines': int
            - 'success': bool
            - 'error': str (if success is False)
            - 'output_file': str (path to output file)
            - 'backup_file': str (path to backup file, if created)
        """
        stats = {
            'processed_lines': 0,
            'modified_lines': 0,
            'success': False,
            'error': None,
            'output_file': None,
            'backup_file': None,
            'warnings': []
        }
        
        try:
            input_path = Path(input_path)
            
            if not input_path.exists():
                stats['error'] = f"Input file not found: {input_path}"
                return stats
            
            # Determine output path
            if output_path is None:
                output_path = input_path
            else:
                output_path = Path(output_path)
                # Ensure output directory exists
                output_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Create backup if requested and overwriting original
            backup_file = None
            if backup_original and output_path == input_path:
                backup_file = input_path.with_suffix(input_path.suffix + '.backup')
                shutil.copy2(input_path, backup_file)
                stats['backup_file'] = str(backup_file)
            
            # Process file line by line using temporary file
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', 
                                           delete=False, suffix='.tmp') as temp_file:
                temp_path = temp_file.name
                line_number = 0
                
                with open(input_path, 'r', encoding='utf-8', errors='replace') as input_file:
                    for line in input_file:
                        line_number += 1
                        
                        # Check if this line contains replacement characters (indicating encoding issues)
                        if '�' in line:
                            stats['warnings'].append({
                                'line': line_number,
                                'message': 'Non-UTF-8 characters replaced with � (replacement character)'
                            })
                        
                        processed_line, was_modified = self.process_line(line)
                        temp_file.write(processed_line)
                        
                        stats['processed_lines'] += 1
                        if was_modified:
                            stats['modified_lines'] += 1
            
            # Move temporary file to final output location
            shutil.move(temp_path, output_path)
            
            stats['success'] = True
            stats['output_file'] = str(output_path)
            
        except Exception as e:
            stats['error'] = str(e)
            # Clean up temporary file if it exists
            try:
                if 'temp_path' in locals():
                    os.unlink(temp_path)
            except:
                pass
        
        return stats
    
    def process_file_content(self, input_path: str) -> Dict[str, any]:
        """
        Process a file and return the masked content (without writing to disk)
        
        Args:
            input_path: Path to input file
            
        Returns:
            Dictionary with processing results:
            - 'content': str (masked content)
            - 'processed_lines': int
            - 'modified_lines': int
            - 'success': bool
            - 'error': str (if success is False)
        """
        result = {
            'content': '',
            'processed_lines': 0,
            'modified_lines': 0,
            'success': False,
            'error': None,
            'warnings': []
        }
        
        try:
            input_path = Path(input_path)
            
            if not input_path.exists():
                result['error'] = f"Input file not found: {input_path}"
                return result
            
            # Process file content line by line
            content_lines = []
            line_number = 0
            
            with open(input_path, 'r', encoding='utf-8', errors='replace') as input_file:
                for line in input_file:
                    line_number += 1
                    
                    # Check if this line contains replacement characters (indicating encoding issues)
                    if '�' in line:
                        result['warnings'].append({
                            'line': line_number,
                            'message': 'Non-UTF-8 characters replaced with � (replacement character)'
                        })
                    
                    processed_line, was_modified = self.process_line(line)
                    content_lines.append(processed_line)
                    
                    result['processed_lines'] += 1
                    if was_modified:
                        result['modified_lines'] += 1
            
            result['content'] = ''.join(content_lines)
            result['success'] = True
            
        except Exception as e:
            result['error'] = str(e)
        
        return result
    
    def get_preview(self, text: str, max_lines: int = 20) -> Tuple[List[str], List[str]]:
        """
        Generate preview of masking operation on sample text
        
        Args:
            text: Input text to preview
            max_lines: Maximum number of lines to process for preview
            
        Returns:
            Tuple of (original_lines, masked_lines)
        """
        original_lines = text.splitlines()
        masked_lines = []
        
        for i, line in enumerate(original_lines[:max_lines]):
            masked_line, _ = self.process_line(line)
            masked_lines.append(masked_line)
        
        return original_lines[:max_lines], masked_lines
    
    def validate_configuration(self) -> Tuple[bool, List[str]]:
        """
        Validate current masking configuration
        
        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []
        
        if not self.top_module_name:
            errors.append("Top module name is required")
        
        if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', self.top_module_name):
            errors.append("Top module name must be a valid identifier")
        
        # Test each regex pattern
        for i, rule in enumerate(self.masking_rules):
            try:
                re.compile(rule['pattern'])
            except re.error as e:
                errors.append(f"Rule {i+1} has invalid regex pattern: {e}")
        
        return len(errors) == 0, errors


# Utility functions for batch processing
def process_files_batch(file_paths: List[str], top_module_name: str, 
                       masking_rules: List[Dict[str, str]], 
                       output_dir: str = None, 
                       backup_original: bool = True) -> Dict[str, any]:
    """
    Process multiple files in batch mode
    
    Args:
        file_paths: List of file paths to process
        top_module_name: Top module name for hierarchy masking
        masking_rules: List of custom masking rules
        output_dir: Directory for output files (None = overwrite originals)
        backup_original: Whether to backup original files
        
    Returns:
        Dictionary with batch processing statistics
    """
    batch_stats = {
        'total_files': len(file_paths),
        'processed_files': 0,
        'failed_files': 0,
        'total_lines_processed': 0,
        'total_lines_modified': 0,
        'file_results': [],
        'errors': []
    }
    
    masking_logic = MaskingLogic(top_module_name, masking_rules)
    
    for file_path in file_paths:
        try:
            # Determine output path
            if output_dir:
                output_path = Path(output_dir) / Path(file_path).name
            else:
                output_path = None
            
            # Process file
            result = masking_logic.process_file(file_path, str(output_path) if output_path else None, backup_original)
            
            batch_stats['file_results'].append({
                'input_file': file_path,
                'result': result
            })
            
            if result['success']:
                batch_stats['processed_files'] += 1
                batch_stats['total_lines_processed'] += result['processed_lines']
                batch_stats['total_lines_modified'] += result['modified_lines']
            else:
                batch_stats['failed_files'] += 1
                batch_stats['errors'].append(f"{file_path}: {result['error']}")
                
        except Exception as e:
            batch_stats['failed_files'] += 1
            batch_stats['errors'].append(f"{file_path}: {str(e)}")
    
    return batch_stats


# For testing purposes
if __name__ == "__main__":
    # Test the masking logic
    test_rules = [
        {"pattern": "secret_data", "replacement": "***MASKED***"},
        {"pattern": r"project_\w+", "replacement": "PROJECT_***"}
    ]
    
    masking = MaskingLogic("hdl_top", test_rules)
    
    # Test hierarchy path masking
    test_line = "Error in hdl_top.cpu.alu.adder.signal_x: secret_data found in project_alpha"
    processed, modified = masking.process_line(test_line)
    
    print(f"Original:  {test_line}")
    print(f"Processed: {processed}")
    print(f"Modified:  {modified}")