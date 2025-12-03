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
    
    # Parse version from app_info.py
    echo "Parsing version from app_info.py..."
    VERSION=$(python3 -c "import sys; sys.path.insert(0, '.'); from app_info import AppInfo; print(AppInfo.APP_VERSION)" | tr -d '\n' | tr -d '\r')
    echo "Version found: $VERSION"
    
    # Parse OS information from /etc/os-release
    echo "Parsing OS information..."
    if [ -f "/etc/os-release" ]; then
        OS_ID=$(grep "^ID=" /etc/os-release | cut -d'=' -f2 | tr -d '"')
        OS_VERSION=$(grep "^VERSION_ID=" /etc/os-release | cut -d'=' -f2 | tr -d '"')
        OS_SUFFIX="${OS_ID}-${OS_VERSION}"
        echo "OS detected: $OS_SUFFIX"
    else
        OS_SUFFIX="linux"
        echo "OS detection failed, using default: $OS_SUFFIX"
    fi
    
    # Create distribution package with version
    PACKAGE_NAME="HAV-KR-Log-Masking-Tool_${VERSION}"
    echo "Creating distribution package: $PACKAGE_NAME"
    mkdir -p "dist/package/$PACKAGE_NAME"
    
    # Copy executable
    cp dist/HAV-KR-Log-Masking-Tool "dist/package/$PACKAGE_NAME/"
    
    # Copy documentation
    cp README.md "dist/package/$PACKAGE_NAME/"
    
    # Copy sample data if exists
    if [ -d "test_data" ]; then
        cp -r test_data "dist/package/$PACKAGE_NAME/"
    fi

    # Copy .masking_config if exists
    if [ -f ".masking_config/config.json" ]; then
        cp -r .masking_config/config.json "dist/package/$PACKAGE_NAME/"
    fi

    # Copy LICENSE file if exists
    if [ -f "LICENSE" ]; then
        cp LICENSE "dist/package/$PACKAGE_NAME/"
    fi

    # Copy release_note.txt if exists
    if [ -f "design_specification/release_note.txt" ]; then
        cp design_specification/release_note.txt "dist/package/$PACKAGE_NAME/"
    fi

    # Create release directory and archive
    echo "Creating release archive..."
    mkdir -p release
    cd dist/package
    ARCHIVE_NAME="${PACKAGE_NAME}-${OS_SUFFIX}.tar.gz"
    tar -czf "../../release/$ARCHIVE_NAME" "$PACKAGE_NAME/"
    cd ../..
    
    echo "Distribution packages created:"
    echo "   - release/${ARCHIVE_NAME}"
    
else
    echo "Build failed!"
    exit 1
fi

echo "Build process completed successfully!"