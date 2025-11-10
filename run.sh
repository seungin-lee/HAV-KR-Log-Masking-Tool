#!/bin/bash
# Log Masking Tool - Launch Script

# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Change to the script directory
cd "$SCRIPT_DIR"

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is required but not installed."
    echo "Please install Python 3 and try again."
    exit 1
fi

# Check if virtual environment exists and activate it
if [ -d ".venv" ]; then
    echo "Activating virtual environment..."
    source .venv/bin/activate
fi

# Check dependencies
echo "Checking dependencies..."
if ! python3 -c "import PyQt5, yaml" &> /dev/null; then
    echo "Missing dependencies detected. Installing..."
    pip install -r requirements.txt
    
    if [ $? -ne 0 ]; then
        echo "Error: Failed to install dependencies."
        echo "Please run: pip install PyQt5 PyYAML"
        exit 1
    fi
fi

# Run the application
echo "Starting Log Masking Tool..."
python3 main.py "$@"