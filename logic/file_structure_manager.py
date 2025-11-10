"""
File Structure Manager for Log Masking Tool

This module handles preservation of directory hierarchy when processing multiple files,
ensuring output files maintain the same relative structure as input files.
"""

import os
import tempfile
import shutil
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
            self.common_root = ""
            return ""
        
        if len(file_paths) == 1:
            # Single file - use its parent directory
            common_root = str(Path(file_paths[0]).parent)
            self.common_root = common_root
            return common_root
        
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
    
    def generate_output_path(self, input_file: str, output_dir: str) -> str:
        """
        Generate output file path with structure preservation (always enabled)
        
        Args:
            input_file: Input file path
            output_dir: Output directory path
            
        Returns:
            str: Generated output file path
        """
        output_dir_path = Path(output_dir)
        
        # Always preserve structure as per new requirements
        if self.common_root is None:
            # Calculate common root if not already done
            self.calculate_common_root([input_file])
        
        # Ensure common_root is not None before using it
        if self.common_root is None:
            # Fallback: use file's parent directory
            self.common_root = str(Path(input_file).parent)
        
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
    
    def prepare_file_mappings(self, input_files: List[str], output_dir: str) -> Dict[str, str]:
        """
        Prepare mapping of input files to output files (always preserves structure)
        
        Args:
            input_files: List of input file paths
            output_dir: Output directory path
            
        Returns:
            Dict[str, str]: Mapping of input_path -> output_path
        """
        # Always calculate common root for structure preservation
        if len(input_files) > 1:
            self.calculate_common_root(input_files)
        
        mappings = {}
        
        for input_file in input_files:
            output_path = self.generate_output_path(input_file, output_dir)
            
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
    
    def determine_output_directory(self, user_specified: Optional[str] = None) -> str:
        """
        Determine output directory based on user specification or default
        
        Args:
            user_specified: User-specified output directory path
            
        Returns:
            str: Final output directory path
        """
        if user_specified and user_specified.strip():
            output_dir = Path(user_specified.strip()).resolve()
        else:
            # Default: output_masking in current directory
            output_dir = Path.cwd() / "output_masking"
        
        # Create directory if it doesn't exist
        try:
            output_dir.mkdir(parents=True, exist_ok=True)
            logging.info(f"Output directory ensured: {output_dir}")
        except (OSError, PermissionError) as e:
            logging.error(f"Failed to create output directory {output_dir}: {e}")
            raise
        
        return str(output_dir)
    
    def check_file_conflicts(self, file_mappings: Dict[str, str]) -> List[str]:
        """
        Check for existing files in output paths
        
        Args:
            file_mappings: Dictionary mapping input paths to output paths
            
        Returns:
            List[str]: List of output paths that already exist
        """
        conflicts = []
        
        for input_path, output_path in file_mappings.items():
            if Path(output_path).exists():
                conflicts.append(output_path)
        
        return conflicts
    
    def safe_write_file(self, content: str, output_path: str, overwrite: bool = False) -> bool:
        """
        Safely write content to file using atomic operations
        
        Args:
            content: Content to write
            output_path: Target file path
            overwrite: Whether to overwrite existing files
            
        Returns:
            bool: True if successful, False otherwise
        """
        output_file = Path(output_path)
        
        # Check if file exists and overwrite is not allowed
        if output_file.exists() and not overwrite:
            logging.warning(f"File exists and overwrite not allowed: {output_path}")
            return False
        
        # Ensure parent directories exist
        if not self.ensure_output_directories(output_path):
            return False
        
        try:
            # Write to temporary file first (atomic operation)
            with tempfile.NamedTemporaryFile(
                mode='w', 
                encoding='utf-8', 
                dir=output_file.parent, 
                delete=False,
                suffix='.tmp'
            ) as temp_file:
                temp_file.write(content)
                temp_path = temp_file.name
            
            # Atomically move temporary file to final destination
            shutil.move(temp_path, output_path)
            logging.info(f"Successfully wrote file: {output_path}")
            return True
            
        except (OSError, IOError, PermissionError) as e:
            logging.error(f"Failed to write file {output_path}: {e}")
            # Clean up temporary file if it exists
            try:
                temp_path_obj = Path(temp_path)
                if temp_path_obj.exists():
                    temp_path_obj.unlink()
            except:
                pass
            return False


# Utility functions for direct use
def prepare_safe_output_structure(input_files: List[str], user_output_dir: Optional[str] = None) -> Tuple[str, Dict[str, str], List[str]]:
    """
    Convenience function to safely prepare output structure with conflict checking
    
    Args:
        input_files: List of input file paths
        user_output_dir: User-specified output directory (None for default)
        
    Returns:
        Tuple[str, Dict[str, str], List[str]]: (output_dir, file_mappings, conflicts)
    """
    manager = FileStructureManager()
    
    # Determine output directory
    output_dir = manager.determine_output_directory(user_output_dir)
    
    # Prepare file mappings with structure preservation
    file_mappings = manager.prepare_file_mappings(input_files, output_dir)
    
    # Check for conflicts
    conflicts = manager.check_file_conflicts(file_mappings)
    
    return output_dir, file_mappings, conflicts