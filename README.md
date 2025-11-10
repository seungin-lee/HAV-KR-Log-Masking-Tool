# Log Masking GUI Tool

A PyQt5-based GUI application for automatically masking sensitive information in log files, with specialized support for SoC (System-on-Chip) hierarchy paths.

## Features

### Core Functionality
- **Interactive File Selection**: TreeView-based file/folder browser with checkbox selection
- **Dynamic Masking Rules**: Table-based editor for custom pattern/replacement rules
- **SoC Hierarchy Masking**: Specialized masking for hardware hierarchy paths
  - Preserves top module and leaf signal names
  - Masks middle path elements with asterisks
  - Example: `hdl_top.cpu.alu.adder.signal` → `hdl_top.*.*.*.signal`
- **Real-time Progress Monitoring**: Live progress bars and status updates
- **Batch Processing**: Handle multiple files with background processing
- **Backup Options**: Automatic backup of original files

### Advanced Features
- **Configuration Management**: Save/load masking configurations (JSON/YAML)
- **Preview Mode**: Preview masking results before processing
- **Flexible Output**: Save to new files or overwrite originals
- **Cross-platform**: Works on Windows, macOS, and Linux

## Installation

### Prerequisites
- Python 3.x (tested with Python 3.10+)
- PyQt5
- PyYAML

### Install Dependencies

```bash
# Clone or download the project
cd log-masking-tool

# Install required packages
pip install -r requirements.txt

# Or install manually
pip install PyQt5 PyYAML
```

### Virtual Environment (Recommended)

```bash
# Create virtual environment
python -m venv .venv

# Activate virtual environment
# Linux/macOS:
source .venv/bin/activate
# Windows:
.venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Usage

### Starting the Application

```bash
# Run the GUI application
python main.py

# Run system tests
python main.py --test

# Show system information
python main.py --info

# Show help
python main.py --help
```

### Basic Workflow

1. **Configure Masking Rules**
   - Set the top module name (e.g., `hdl_top`, `tb_top`)
   - Add custom masking patterns and replacements
   - Use the preview feature to test your rules

2. **Select Files**
   - Use "Select Files..." for individual files
   - Use "Select Folder..." for entire directories
   - Uncheck unwanted files in the tree view

3. **Configure Output Options**
   - Choose whether to backup original files
   - Select output directory or overwrite originals
   - Set overwrite behavior for existing files

4. **Start Processing**
   - Click "Start Masking" to begin processing
   - Monitor progress in real-time
   - Review results in the results panel

## Configuration

### Configuration File Location
The application stores configuration in `.masking_config/config.json` in the current directory.

### Sample Configuration

```json
{
  "top_module_name": "hdl_top",
  "masking_rules": [
    {
      "pattern": "secret_pattern_\\d+",
      "replacement": "SECRET_***"
    },
    {
      "pattern": "project_\\w+", 
      "replacement": "PROJECT_***"
    },
    {
      "pattern": "CUST_\\d+",
      "replacement": "CUSTOMER_***"
    }
  ]
}
```

### Rule Patterns
Rules use Python regular expressions. Common patterns:
- `\\d+` - Match one or more digits
- `\\w+` - Match one or more word characters
- `\\b` - Word boundary
- `[A-Z]+` - Match uppercase letters
- `.*` - Match any characters

## Architecture

### Project Structure

```
log-masking-tool/
├── main.py                 # Application entry point
├── requirements.txt        # Python dependencies
├── config/                 # Configuration management
│   ├── __init__.py
│   └── config_manager.py
├── logic/                  # Core processing logic
│   ├── __init__.py
│   ├── masking_logic.py    # Masking algorithms
│   └── worker_thread.py    # Async processing
├── gui/                    # GUI components
│   ├── __init__.py
│   ├── main_window.py      # Main application window
│   ├── file_selector.py    # File selection interface
│   └── rules_editor.py     # Rules editing interface
├── test_data/              # Sample files for testing
│   ├── sample_log.log
│   └── testbench_log.txt
└── .masking_config/        # Auto-generated config directory
    └── config.json
```

### Key Components

- **ConfigManager**: Persistent configuration storage and retrieval
- **MaskingLogic**: Core masking algorithms and file processing
- **MaskingWorkerThread**: Asynchronous file processing with progress reporting
- **FileSelector**: Interactive file/folder selection with tree view
- **RulesEditor**: Dynamic masking rules management
- **MainWindow**: Main GUI orchestrating all components

## Examples

### SoC Hierarchy Path Masking

**Input:**
```
[INFO] Signal hdl_top.cpu.alu.adder.carry_out = 1'b1
[ERROR] Invalid data at hdl_top.memory.controller.bank_select.addr[31:0]
[DEBUG] tb_top.dut.processor.execution_unit.result ready
```

**Output (with hdl_top as top module):**
```
[INFO] Signal hdl_top.*.*.*.carry_out = 1'b1
[ERROR] Invalid data at hdl_top.*.*.*.addr[31:0]
[DEBUG] tb_top.dut.processor.execution_unit.result ready
```

### Custom Pattern Masking

**Rules:**
- Pattern: `project_\\w+` → Replacement: `PROJECT_***`
- Pattern: `CUST_\\d+` → Replacement: `CUSTOMER_***`

**Input:**
```
[INFO] Starting project_alpha simulation
[WARNING] Customer CUST_1234 exceeded quota
```

**Output:**
```
[INFO] Starting PROJECT_*** simulation
[WARNING] Customer CUSTOMER_*** exceeded quota
```

## Development

### Running Tests

```bash
# Run built-in tests
python main.py --test

# Test individual components
python -m config.config_manager
python -m logic.masking_logic
python -m gui.file_selector
```

### Code Style
The codebase follows Python PEP 8 style guidelines with comprehensive docstrings and type hints where applicable.

### Extending Functionality

1. **Adding New Masking Rules**: Extend `MaskingLogic` class
2. **Custom File Formats**: Modify file validation in `worker_thread.py`
3. **Additional GUI Components**: Add new widgets in `gui/` directory
4. **Configuration Options**: Extend `ConfigManager` class

## Troubleshooting

### Common Issues

1. **PyQt5 Installation Problems**
   ```bash
   # Try installing with conda (if available)
   conda install pyqt
   
   # Or use specific PyQt5 version
   pip install PyQt5==5.15.11
   ```

2. **Configuration File Errors**
   - Delete `.masking_config/config.json` to reset to defaults
   - Check JSON syntax if manually editing configuration

3. **File Processing Errors**
   - Ensure files are UTF-8 encoded text files
   - Check file permissions for read/write access
   - Verify adequate disk space for output files

4. **GUI Display Issues**
   - Try different Qt styles: `app.setStyle("Fusion")`
   - Check display scaling settings on high-DPI monitors

### Performance Tips

- Process files in smaller batches for very large datasets
- Use SSD storage for better I/O performance
- Close other applications when processing many large files
- Monitor memory usage with large file counts

## License

This project is licensed under the MIT License. See LICENSE file for details.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes with appropriate tests
4. Submit a pull request

## Support

For issues, questions, or feature requests, please create an issue in the project repository or contact the development team.

---

**Version**: 1.0  
**Last Updated**: November 2025  
**Supported Platforms**: Windows, macOS, Linux  
**Python Compatibility**: 3.8+