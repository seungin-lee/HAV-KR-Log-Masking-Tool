"""
File Structure Manager for Log Masking Tool

This module handles preservation of directory hierarchy when processing multiple files,
ensuring output files maintain the same relative structure as input files.
"""

import os
from pathlib import Path
from typing import List, Dict, Optional, Tuple
import logging


class FileStructureManager:
    """
    Manages file structure preservation during masking operations
    """
    
    def __init__(self):
        """Initialize the file structure manager"""
        self.common_root = None
        self.file_mappings = {}  # input_path -> output_path mapping
        
    def calculate_common_root(self, file_paths: List[str]) -> str:
        """
        Calculate the common root directory of all input files
        
        Args:
            file_paths: List of input file paths
            
        Returns:
            str: Common root directory path
        """
        if not file_paths:
            return ""
        
        if len(file_paths) == 1:
            # Single file - use its parent directory
            return str(Path(file_paths[0]).parent)
        
        # Convert to Path objects
        paths = [Path(p).resolve() for p in file_paths]
        
        # Find common parent by comparing path parts
        common_parts = []
        min_parts = min(len(p.parts) for p in paths)
        
        for i in range(min_parts):
            part = paths[0].parts[i]
            if all(p.parts[i] == part for p in paths):
                common_parts.append(part)
            else:
                break
        
        if not common_parts:
            # No common directory found, use root
            return str(Path("/"))
        
        common_root = str(Path(*common_parts))
        self.common_root = common_root
        return common_root
    
    def get_relative_path(self, file_path: str, root_path: str) -> str:
        """
        Calculate relative path from root to file
        
        Args:
            file_path: Absolute path to the file
            root_path: Root directory path
            
        Returns:
            str: Relative path from root to file
        """
        try:
            file_path_obj = Path(file_path).resolve()
            root_path_obj = Path(root_path).resolve()
            
            # Calculate relative path
            relative_path = file_path_obj.relative_to(root_path_obj)
            return str(relative_path)
        
        except ValueError:
            # File is not under root path - use just filename
            return Path(file_path).name
    
    def generate_output_path(self, input_file: str, output_dir: str, 
                           preserve_structure: bool = True) -> str:
        """
        Generate output file path with optional structure preservation
        
        Args:
            input_file: Input file path
            output_dir: Output directory path
            preserve_structure: Whether to preserve directory structure
            
        Returns:
            str: Generated output file path
        """
        output_dir_path = Path(output_dir)
        
        if not preserve_structure:
            # Just use filename in output directory
            filename = Path(input_file).name
            return str(output_dir_path / filename)
        
        # Preserve structure
        if self.common_root is None:
            # Calculate common root if not already done
            self.calculate_common_root([input_file])
        
        relative_path = self.get_relative_path(input_file, self.common_root)
        output_path = output_dir_path / relative_path
        
        return str(output_path)
    
    def ensure_output_directories(self, output_path: str) -> bool:
        """
        Ensure all parent directories for output path exist
        
        Args:
            output_path: Full output file path
            
        Returns:
            bool: True if directories were created/exist, False on error
        """
        try:
            output_file_path = Path(output_path)
            parent_dir = output_file_path.parent
            
            # Create parent directories if they don't exist
            parent_dir.mkdir(parents=True, exist_ok=True)
            
            return True
            
        except (OSError, PermissionError) as e:
            logging.error(f"Failed to create directories for {output_path}: {e}")
            return False
    
    def prepare_file_mappings(self, input_files: List[str], output_dir: str, 
                            preserve_structure: bool = True) -> Dict[str, str]:
        """
        Prepare mapping of input files to output files
        
        Args:
            input_files: List of input file paths
            output_dir: Output directory path
            preserve_structure: Whether to preserve directory structure
            
        Returns:
            Dict[str, str]: Mapping of input_path -> output_path
        """
        if preserve_structure and len(input_files) > 1:
            # Calculate common root for multiple files
            self.calculate_common_root(input_files)
        
        mappings = {}
        
        for input_file in input_files:
            output_path = self.generate_output_path(
                input_file, output_dir, preserve_structure
            )
            
            # Ensure output directory exists
            if not self.ensure_output_directories(output_path):
                logging.warning(f"Could not create directories for {output_path}")
            
            mappings[input_file] = output_path
        
        self.file_mappings = mappings
        return mappings
    
    def get_output_path(self, input_file: str) -> Optional[str]:
        """
        Get output path for a given input file
        
        Args:
            input_file: Input file path
            
        Returns:
            Optional[str]: Output path if mapping exists, None otherwise
        """
        return self.file_mappings.get(input_file)
    
    def validate_output_paths(self) -> Tuple[bool, List[str]]:
        """
        Validate all output paths for potential conflicts
        
        Returns:
            Tuple[bool, List[str]]: (is_valid, list_of_conflicts)
        """
        conflicts = []
        output_paths = list(self.file_mappings.values())
        
        # Check for duplicate output paths
        seen_paths = set()
        for output_path in output_paths:
            if output_path in seen_paths:
                conflicts.append(f"Duplicate output path: {output_path}")
            seen_paths.add(output_path)
        
        # Check for existing files (if overwrite is not enabled)
        for input_file, output_path in self.file_mappings.items():
            if Path(output_path).exists():
                conflicts.append(f"Output file already exists: {output_path}")
        
        return len(conflicts) == 0, conflicts


# Utility functions for direct use
def preserve_directory_structure(input_files: List[str], output_dir: str) -> Dict[str, str]:
    """
    Convenience function to generate structure-preserving file mappings
    
    Args:
        input_files: List of input file paths
        output_dir: Output directory path
        
    Returns:
        Dict[str, str]: Mapping of input_path -> output_path
    """
    manager = FileStructureManager()
    return manager.prepare_file_mappings(input_files, output_dir, preserve_structure=True)


def flatten_directory_structure(input_files: List[str], output_dir: str) -> Dict[str, str]:
    """
    Convenience function to generate flat file mappings (no structure preservation)
    
    Args:
        input_files: List of input file paths
        output_dir: Output directory path
        
    Returns:
        Dict[str, str]: Mapping of input_path -> output_path
    """
    manager = FileStructureManager()
    return manager.prepare_file_mappings(input_files, output_dir, preserve_structure=False)