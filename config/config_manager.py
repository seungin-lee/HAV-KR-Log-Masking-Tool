"""
Configuration Manager for Log Masking GUI Tool

This module handles configuration file (JSON/YAML) management for:
- Top module name setting
- Dynamic masking rules (word patterns and replacements)
- Persistent storage and retrieval of user preferences
"""

import json
import yaml
import os
from typing import Dict, List, Optional, Tuple
from pathlib import Path


class ConfigManager:
    """
    Manages application configuration including:
    - Top module name for SoC hierarchy path masking
    - Custom masking rules (pattern -> replacement mapping)
    - Persistent storage to .masking_config/config.json
    """
    
    def __init__(self, config_dir: str = ".masking_config"):
        """
        Initialize ConfigManager with default config directory
        
        Args:
            config_dir: Directory name for storing configuration files
        """
        self.config_dir = Path(config_dir)
        self.config_file = self.config_dir / "config.json"
        
        # Internal data storage
        self._top_module_name = ""
        self._hierarchy_delimiter = "."  # Default to dot delimiter
        self._mask_flattening = False  # Default to not masking flattening
        self._masking_rules = []  # List of {"pattern": str, "replacement": str}
        
        # Ensure config directory exists
        self.config_dir.mkdir(exist_ok=True)
        
        # Load existing configuration
        self.load_config()
    
    def load_config(self) -> None:
        """
        Load configuration from disk. Creates empty config if file doesn't exist.
        """
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config_data = json.load(f)
                
                self._top_module_name = config_data.get('top_module_name', '')
                self._hierarchy_delimiter = config_data.get('hierarchy_delimiter', '.')
                self._mask_flattening = config_data.get('mask_flattening', False)
                self._masking_rules = config_data.get('masking_rules', [])
                
                print(f"Configuration loaded from {self.config_file}")
            except (json.JSONDecodeError, FileNotFoundError) as e:
                print(f"Error loading config: {e}. Using default configuration.")
                self._create_default_config()
        else:
            print("No existing configuration found. Creating default.")
            self._create_default_config()
    
    def _create_default_config(self) -> None:
        """
        Create default configuration with sample values
        """
        self._top_module_name = "hdl_top"
        self._hierarchy_delimiter = "."  # Default to dot delimiter
        self._mask_flattening = False  # Default to not masking flattening
        self._masking_rules = [
            {"pattern": "project_alpha", "replacement": "PROJECT_***"},
            {"pattern": r"\b[A-Z]{2,}_\d{4}\b", "replacement": "CODE_****"}
        ]
        self.save_config()
    
    def save_config(self) -> None:
        """
        Save current configuration to disk immediately for persistence
        """
        config_data = {
            'top_module_name': self._top_module_name,
            'hierarchy_delimiter': self._hierarchy_delimiter,
            'mask_flattening': self._mask_flattening,
            'masking_rules': self._masking_rules
        }
        
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config_data, f, indent=2, ensure_ascii=False)
            # print(f"Configuration saved to {self.config_file}")  # Removed noisy output
        except Exception as e:
            print(f"Error saving config: {e}")
    
    def load_config_from_file(self, file_path: str) -> bool:
        """
        Load configuration from a specific file path.
        The loaded config is saved to the default location (.masking_config/config.json)
        
        Args:
            file_path: Path to the configuration file to load
            
        Returns:
            bool: True if successfully loaded, False otherwise
        """
        try:
            file_path = Path(file_path)
            
            if not file_path.exists():
                print(f"Configuration file not found: {file_path}")
                return False
            
            # Determine file format by extension
            if file_path.suffix.lower() in ['.yaml', '.yml']:
                with open(file_path, 'r', encoding='utf-8') as f:
                    config_data = yaml.safe_load(f)
            else:  # Assume JSON
                with open(file_path, 'r', encoding='utf-8') as f:
                    config_data = json.load(f)
            
            # Update internal configuration
            self._top_module_name = config_data.get('top_module_name', '')
            self._masking_rules = config_data.get('masking_rules', [])
            
            # Save to default location (does not modify the original file)
            self.save_config()
            
            # print(f"Configuration loaded from {file_path} and saved to {self.config_file}")  # GUI will handle messaging
            return True
            
        except Exception as e:
            print(f"Error loading config from {file_path}: {e}")
            return False
    
    @property
    def top_module_name(self) -> str:
        """Get the current top module name"""
        return self._top_module_name
    
    @top_module_name.setter
    def top_module_name(self, value: str) -> None:
        """
        Set top module name (no automatic save - use save_config() explicitly)
        
        Args:
            value: New top module name (e.g., "hdl_top", "tb_top")
        """
        self._top_module_name = value.strip()
    
    @property
    def hierarchy_delimiter(self) -> str:
        """Get the current hierarchy delimiter"""
        return self._hierarchy_delimiter
    
    @hierarchy_delimiter.setter
    def hierarchy_delimiter(self, value: str) -> None:
        """
        Set hierarchy delimiter (no automatic save - use save_config() explicitly)
        
        Args:
            value: New delimiter ('.' or '/')
        """
        if value in ['.', '/']:
            self._hierarchy_delimiter = value
        else:
            raise ValueError("Hierarchy delimiter must be '.' or '/'")
    
    @property
    def mask_flattening(self) -> bool:
        """Get the current mask flattening option"""
        return self._mask_flattening
    
    @mask_flattening.setter
    def mask_flattening(self, value: bool) -> None:
        """
        Set mask flattening option (no automatic save - use save_config() explicitly)
        
        Args:
            value: True to enable flattening masking, False to disable
        """
        self._mask_flattening = bool(value)
    
    def get_masking_rules(self) -> List[Dict[str, str]]:
        """
        Get current list of masking rules
        
        Returns:
            List of dictionaries with 'pattern' and 'replacement' keys
        """
        return self._masking_rules.copy()
    
    def add_masking_rule(self, pattern: str, replacement: str) -> None:
        """
        Add a new masking rule (no automatic save - use save_config() explicitly)
        
        Args:
            pattern: Pattern to match (can be regex)
            replacement: Replacement text
        """
        rule = {"pattern": pattern.strip(), "replacement": replacement.strip()}
        self._masking_rules.append(rule)
    
    def update_masking_rule(self, index: int, pattern: str, replacement: str) -> bool:
        """
        Update existing masking rule at given index (no automatic save - use save_config() explicitly)
        
        Args:
            index: Index of rule to update
            pattern: New pattern
            replacement: New replacement text
            
        Returns:
            bool: True if successfully updated, False if index is invalid
        """
        if 0 <= index < len(self._masking_rules):
            self._masking_rules[index] = {
                "pattern": pattern.strip(),
                "replacement": replacement.strip()
            }
            return True
        return False
    
    def delete_masking_rule(self, index: int) -> bool:
        """
        Delete masking rule at given index (no automatic save - use save_config() explicitly)
        
        Args:
            index: Index of rule to delete
            
        Returns:
            bool: True if successfully deleted, False if index is invalid
        """
        if 0 <= index < len(self._masking_rules):
            self._masking_rules.pop(index)
            return True
        return False
    
    def clear_masking_rules(self) -> None:
        """
        Clear all masking rules (no automatic save - use save_config() explicitly)
        """
        self._masking_rules.clear()
    
    def set_masking_rules(self, rules: List[Dict[str, str]]) -> None:
        """
        Set masking rules with a new list (no automatic save - use save_config() explicitly)
        This replaces all existing rules while preserving the order from the input list.
        
        Args:
            rules: List of rule dictionaries with 'pattern' and 'replacement' keys
        """
        self._masking_rules = [rule.copy() for rule in rules]
    
    def is_valid_config(self) -> Tuple[bool, List[str]]:
        """
        Validate current configuration
        
        Returns:
            Tuple of (is_valid, list_of_error_messages)
        """
        errors = []
        
        if not self._top_module_name:
            errors.append("Top module name is required")
        
        # Validate masking rules
        for i, rule in enumerate(self._masking_rules):
            if not rule.get('pattern'):
                errors.append(f"Rule {i+1}: Pattern cannot be empty")
            if not rule.get('replacement'):
                errors.append(f"Rule {i+1}: Replacement cannot be empty")
        
        return len(errors) == 0, errors
    
    def export_config(self, file_path: str, format: str = 'json') -> bool:
        """
        Export current configuration to a file
        
        Args:
            file_path: Target file path
            format: Export format ('json' or 'yaml')
            
        Returns:
            bool: True if successfully exported, False otherwise
        """
        try:
            config_data = {
                'top_module_name': self._top_module_name,
                'hierarchy_delimiter': self._hierarchy_delimiter,
                'mask_flattening': self._mask_flattening,
                'masking_rules': self._masking_rules
            }
            
            with open(file_path, 'w', encoding='utf-8') as f:
                if format.lower() == 'yaml':
                    yaml.dump(config_data, f, default_flow_style=False, allow_unicode=True)
                else:  # JSON
                    json.dump(config_data, f, indent=2, ensure_ascii=False)
            
            print(f"Configuration exported to {file_path}")
            return True
            
        except Exception as e:
            print(f"Error exporting config to {file_path}: {e}")
            return False


# For testing purposes
if __name__ == "__main__":
    # Test the ConfigManager
    config = ConfigManager()
    
    print(f"Top module: {config.top_module_name}")
    print(f"Rules: {config.get_masking_rules()}")
    
    # Test adding rules
    config.add_masking_rule("test_pattern", "TEST_***")
    print(f"After adding rule: {config.get_masking_rules()}")
    
    # Test validation
    is_valid, errors = config.is_valid_config()
    print(f"Config valid: {is_valid}, Errors: {errors}")