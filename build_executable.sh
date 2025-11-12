#!/bin/bash
# Build script for HAV KR Log Masking Tool
# Creates standalone executable for distribution

set -e  # Exit on any error

echo "Building HAV KR Log Masking Tool..."

# Check if virtual environment is activated
if [[ "$VIRTUAL_ENV" == "" ]]; then
    echo "Activating virtual environment..."
    source .venv/bin/activate
fi

# Install PyInstaller if not installed
if ! pip show pyinstaller >/dev/null 2>&1; then
    echo "Installing PyInstaller..."
    pip install pyinstaller
fi

# Clean previous builds
echo "Cleaning previous builds..."
rm -rf build/ dist/ *.spec

# Build executable
echo "Building executable..."
pyinstaller \
    --onefile \
    --windowed \
    --add-data "gui/splash.jpg:gui/" \
    --add-data "app_info.py:." \
    --name "HAV-KR-Log-Masking-Tool" \
    --distpath "dist" \
    main.py

# Check if build was successful
if [ -f "dist/HAV-KR-Log-Masking-Tool" ]; then
    echo "Build successful!"
    echo "Executable size: $(du -h dist/HAV-KR-Log-Masking-Tool | cut -f1)"
    echo "Location: $(pwd)/dist/HAV-KR-Log-Masking-Tool"
    
    # Create distribution package
    echo "Creating distribution package..."
    mkdir -p dist/package/HAV-KR-Log-Masking-Tool
    
    # Copy executable
    cp dist/HAV-KR-Log-Masking-Tool dist/package/HAV-KR-Log-Masking-Tool/
    
    # Copy documentation
    cp README.md dist/package/HAV-KR-Log-Masking-Tool/
    
    # Copy sample data if exists
    if [ -d "test_data" ]; then
        cp -r test_data dist/package/HAV-KR-Log-Masking-Tool/
    fi

    # Copy .masking_config if exists
    if [ -d ".masking_config" ]; then
        cp -r .masking_config dist/package/HAV-KR-Log-Masking-Tool/
    fi

    # Create archive
    cd dist/package
    tar -czf HAV-KR-Log-Masking-Tool-linux.tar.gz HAV-KR-Log-Masking-Tool/
    zip -r HAV-KR-Log-Masking-Tool-linux.zip HAV-KR-Log-Masking-Tool/ >/dev/null 2>&1
    cd ../..
    
    echo "Distribution packages created:"
    echo "   - dist/package/HAV-KR-Log-Masking-Tool-linux.tar.gz"
    echo "   - dist/package/HAV-KR-Log-Masking-Tool-linux.zip"
    
else
    echo "Build failed!"
    exit 1
fi

echo "Build process completed successfully!"