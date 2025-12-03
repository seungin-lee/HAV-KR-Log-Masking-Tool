# HAV KR Log Masking Tool

A PyQt5-based GUI application for automatically masking sensitive information in SoC (System-on-Chip) log files, with specialized support for hardware hierarchy paths and enterprise-grade file processing.

![Main Window](design_specification/main_window.png)
![Preview Window](design_specification/preview_window.png)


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
- **Dynamic Pattern Management**: Add custom masking rules using Python regex patterns
  - Real-time pattern addition through GUI
  - Support for complex regex expressions (`\d+`, `\w+`, `[A-Z]+`, etc.)
  - Pattern validation and testing
- **Configuration Management**: Save/load masking configurations
- **Preview Window**: Side-by-side before/after comparison with line numbers
- **Safe File Processing**: UTF-8 validation, error handling, original file protection
- **Hierarchical File Selection**: TreeView with checkbox selection
- **Container-based Builds**: Multi-distribution Linux support

## Installation

### Quick Setup

```bash
# Install dependencies
pip install -r requirements.txt

# Or install manually
pip install PyQt5 PyYAML

# Run the application
python main.py
```

### Virtual Environment (Recommended)

```bash
python3 -m venv .venv
source .venv/bin/activate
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

```bash
# Build locally
make build-local

# Build for specific distribution
make build-rocky8
make build-ubuntu20.04
make build-ubuntu22.04

# Build for all distributions
make build-all
```

Output: `dist/HAV-KR-Log-Masking-Tool`

### Basic Workflow

1. **Configure Masking Rules**
   - Set the top module name (e.g., `hdl_top`, `tb_top`)
   - Set hierarchy delimiter (default: `.` for dot, can be changed to `/` for slash)
   - **Flattening Masking**: Enable to handle compiler-flattened paths (e.g., `tb_dut_a_b_c.d.e` → `tb_dut<FLATTENING>.*.e`)
   - Add custom masking patterns and replacements
   - **Order Matters**: Rules are applied sequentially in the order listed
   - **Reorder Rules**: Select a rule and use "↑ Move Up" or "↓ Move Down" buttons to change rule order
   - **Important**: Changes are stored in memory only until you click "Save Configuration"

2. **Save/Load Configuration**
   - **Save**: Click "Save Configuration" button to save current rules (including order) to `.masking_config/config.json`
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

**Rule Application Order**: Rules are applied in the order they appear in the array. The first rule is applied first, followed by the second rule on the result of the first, and so on. Use the Move Up/Down buttons in the GUI to reorder rules as needed.

### Dynamic Pattern Addition

Add custom masking rules using Python regex patterns through the GUI:

**Common Patterns:**
- `\\d+` - Match digits: `123`, `4567`
- `\\w+` - Match word characters: `project_name`, `signal123`
- `[A-Z]{2,}` - Match uppercase: `CPU`, `MEMORY`
- `\\b\\w+_v\\d+` - Match versions: `project_v1`, `design_v2`
- `CUST_\\d+` - Match customer IDs: `CUST_1234`

**Advanced Examples:**
```
Pattern: "(project|design)_\\w+"     → Replacement: "***_PROJECT"
Pattern: "\\b[A-Z]{3,}_\\d+"        → Replacement: "***_ID"
Pattern: "secret_[a-z0-9]+"         → Replacement: "***_SECRET"
```

**Key Components:**
- **GUI**: File selection, rules editor, preview window
- **Logic**: SoC hierarchy masking, regex processing
- **Config**: Save/load configurations, pattern management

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

### Flattening Masking (Compiler-Flattened Paths)

When enabled, handles compiler-flattened hierarchy paths where intermediate modules are concatenated into the top module name.

**Input (with flattening enabled):**
```
[INFO] tb_dut_a_b_c.d.e = 1'b0
[ERROR] Signal tb_dut_module1_module2.submodule.data[7:0] corrupted
```

**Output (with tb_dut as top module, flattening enabled):**
```
[INFO] tb_dut<FLATTENING>.*.e = 1'b0
[ERROR] Signal tb_dut<FLATTENING>.*.data[7:0] corrupted
```

**Note**: The text between the top module name and the first delimiter is replaced with `<FLATTENING>` marker, and remaining hierarchy is masked normally.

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
   - Click "Save Configuration" 
   - Rules are now saved to `.masking_config/config.json`

4. **Load existing config**:
   - Click "Load Configuration"
   - Select external JSON/YAML file

## Development

```bash
# Development setup
make dev-setup

# Run tests
python main.py --test

# Build
make build-local
```