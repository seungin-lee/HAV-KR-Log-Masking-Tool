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
- **Configuration Management**: Save/load masking configurations with explicit save control
  - Manual save: Changes are stored in memory until "Save Configuration" is clicked
  - Load external configs: Import JSON/YAML files without modifying originals
- **Preview Window**: Separate window for side-by-side before/after comparison
  - File-based preview with line numbers
  - Real-time rule application
  - Synchronized scrolling between original and masked content
- **Safe Output Management**: Always preserves original files with separate output directory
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

# For building executable (development only)
pip install pyinstaller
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

## Building Executable

### For Distribution

To create a standalone executable for distribution:

```bash
# Install PyInstaller
pip install pyinstaller

# Build single executable file
pyinstaller --onefile --windowed --name "HAV-KR-Log-Masking-Tool" main.py

# Build with custom icon (if you have one)
pyinstaller --onefile --windowed --icon=icon.ico --name "HAV-KR-Log-Masking-Tool" main.py

# Include data files (splash image, etc.)
pyinstaller --onefile --windowed --add-data "gui/splash.jpg;gui/" --name "HAV-KR-Log-Masking-Tool" main.py
```

### Build Options Explained

- `--onefile`: Creates single executable file
- `--windowed`: No console window (GUI only)  
- `--name`: Custom executable name
- `--icon`: Custom icon file (.ico on Windows)
- `--add-data`: Include additional files (format: "source;destination")

### Platform-specific Builds

**Windows:**
```bash
pyinstaller --onefile --windowed --add-data "gui/splash.jpg;gui/" --name "HAV-KR-Log-Masking-Tool" main.py
```

**Linux/macOS:**
```bash
pyinstaller --onefile --windowed --add-data "gui/splash.jpg:gui/" --name "HAV-KR-Log-Masking-Tool" main.py
```

The executable will be created in the `dist/` directory.

### Distribution Package

For complete distribution package:

```bash
# Create distribution directory
mkdir -p dist/HAV-KR-Log-Masking-Tool

# Build executable
pyinstaller --onefile --windowed --add-data "gui/splash.jpg;gui/" --name "HAV-KR-Log-Masking-Tool" main.py

# Copy additional files
cp README.md dist/HAV-KR-Log-Masking-Tool/
cp -r test_data/ dist/HAV-KR-Log-Masking-Tool/ 2>/dev/null || :

# Create archive
cd dist
zip -r HAV-KR-Log-Masking-Tool.zip HAV-KR-Log-Masking-Tool/
```

### Basic Workflow

1. **Configure Masking Rules**
   - Set the top module name (e.g., `hdl_top`, `tb_top`)
   - Add custom masking patterns and replacements
   - **Important**: Changes are stored in memory only until you click "💾 Save Configuration"

2. **Save/Load Configuration**
   - **Save**: Click "Save Configuration" button to save current rules to `.masking_config/config.json`
   - **Load**: Click "Load Configuration" to import external JSON/YAML config files
   - External configs are copied to local config directory (originals remain unchanged)

3. **Preview Results**
   - Click "Preview" button to open separate preview window
   - Select a file from dropdown or browse for files
   - View side-by-side comparison with line numbers and highlighting

4. **Select Files**
   - Use "Select Files..." for individual files
   - Use "Select Folder..." for entire directories
   - Uncheck unwanted files in the tree view

5. **Start Processing**
   - Click "Start Masking" to begin processing
   - Original files are never modified (output goes to separate directory)
   - Monitor progress in real-time

## Configuration

### Configuration File Location
The application stores configuration in `.masking_config/config.json` in the current directory.

**Important**: Configuration changes are only saved when you explicitly click "Save Configuration" button.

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
│   ├── rules_editor.py     # Rules editing interface
│   ├── preview_window.py   # Preview comparison window
│   └── splash.jpg          # Splash screen image
├── test_data/              # Sample files for testing
│   ├── sample_log.log
│   └── testbench_log.txt
└── .masking_config/        # Auto-generated config directory
    └── config.json
```

### Key Components

- **ConfigManager**: Configuration storage with explicit save/load functionality
- **MaskingLogic**: Core masking algorithms and file processing
- **WorkerThread**: Asynchronous file processing with progress reporting
- **FileSelector**: Interactive file/folder selection with tree view
- **RulesEditor**: Dynamic masking rules management with save/load buttons
- **PreviewWindow**: Separate window for side-by-side masking preview
- **MainWindow**: Main GUI orchestrating all components
- **AppInfo**: Centralized application metadata management

## Key Features in Detail

### Configuration Management
The application uses a **explicit save** approach:
- Rule changes are stored in memory until "Save Configuration" is clicked
- No automatic saving prevents accidental configuration changes
- External config files can be loaded without modifying originals

### Preview Window
- **Separate window**: Independent from main window for better workflow
- **File selection**: Dropdown list or browse button for file selection  
- **Side-by-side comparison**: Original content vs. masked content
- **Line numbers**: Both sides show line numbers for easy reference
- **Synchronized scrolling**: Scroll both sides together
- **Change highlighting**: Modified lines are highlighted

### Safe File Processing
- **Original protection**: Source files are never modified
- **Directory structure preservation**: Output maintains input folder structure
- **Automatic output directory**: Creates `./output_masking` if not specified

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

### Configuration Workflow Example

1. **Add rules** (stored in memory only):
   ```
   Add Rule: pattern="secret_\\d+" replacement="SECRET_***"
   Add Rule: pattern="PROJ_\\w+" replacement="PROJECT_***"
   ```

2. **Test with preview**:
   - Click "Preview" button
   - Select test file
   - Verify masking results

3. **Save configuration**:
   - Click "💾 Save Configuration" 
   - Rules are now saved to `.masking_config/config.json`

4. **Load existing config**:
   - Click "📁 Load Configuration"
   - Select external JSON/YAML file
   - Config is imported to local directory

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
   - Remember to click "Save Configuration" to persist changes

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