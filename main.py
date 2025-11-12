"""
Log Masking GUI Tool - Main Entry Point

A PyQt5-based GUI application for automatically masking sensitive information
in log files, with special support for SoC hierarchy paths.

Features:
- Interactive file/folder selection with tree view
- Dynamic masking rules editor
- SoC hierarchy path masking (preserving top and leaf, masking middle elements)
- Real-time progress monitoring
- Batch file processing with backup options
- Configuration save/load functionality

Usage:
    python main.py

Requirements:
    - Python 3.x
    - PyQt5
    - PyYAML (for YAML configuration files)
"""

# Import app info before other imports to get version info
import sys
import os
from pathlib import Path

# Add current directory to Python path for imports
current_dir = Path(__file__).parent.absolute()
sys.path.insert(0, str(current_dir))

from app_info import AppInfo

# Update docstring with dynamic info
__doc__ = __doc__.rstrip() + f"""

Author: {AppInfo.AUTHOR_NAME}
Version: {AppInfo.APP_VERSION}
"""

# Continue with other imports
from PyQt5.QtWidgets import QApplication, QMessageBox, QSplashScreen
from PyQt5.QtCore import Qt, QTimer, QRect
from PyQt5.QtGui import QIcon, QPixmap, QPainter, QFont, QColor, QPen, QLinearGradient
from gui.main_window import MainWindow
from gui.message_utils import show_scrollable_message


def create_splash_screen() -> QSplashScreen:
    """
    Create a splash screen for application startup
    
    Returns:
        QSplashScreen: Configured splash screen widget
    """
    # Load splash image
    splash_image_path = os.path.join(current_dir, AppInfo.SPLASH_IMAGE_PATH)
    
    if os.path.exists(splash_image_path):
        # Load image from file
        pixmap = QPixmap(splash_image_path)
        
        # Scale image if needed (maintain aspect ratio)
        if pixmap.width() > AppInfo.SPLASH_WIDTH or pixmap.height() > AppInfo.SPLASH_HEIGHT:
            pixmap = pixmap.scaled(AppInfo.SPLASH_WIDTH, AppInfo.SPLASH_HEIGHT, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        
        # Add text overlay on the image
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Get application info from central location
        splash_info = AppInfo.get_splash_info()
        app_name = splash_info['app_name']
        version = splash_info['version']
        author = splash_info['author']
        email = splash_info['email']
        
        # Semi-transparent background for text
        painter.fillRect(0, pixmap.height() - 80, pixmap.width(), 80, QColor(0, 0, 0, 128))
        
        # Application name
        title_font = QFont("Arial", 16, QFont.Bold)
        painter.setFont(title_font)
        painter.setPen(Qt.white)
        painter.drawText(10, pixmap.height() - 60, app_name)
        
        # Version
        info_font = QFont("Arial", 10)
        painter.setFont(info_font)
        painter.setPen(QColor(220, 220, 220))
        painter.drawText(10, pixmap.height() - 40, version)
        
        # Author info
        painter.drawText(10, pixmap.height() - 25, f"By {author}")
        painter.drawText(10, pixmap.height() - 10, email)
        
        painter.end()
    else:
        # Fallback: create a simple splash screen if image not found
        pixmap = QPixmap(500, 300)
        pixmap.fill(Qt.white)
        
        # Draw fallback content
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Draw gradient background
        gradient = QLinearGradient(0, 0, 0, pixmap.height())
        gradient.setColorAt(0, Qt.white)
        gradient.setColorAt(1, QColor(240, 240, 255))
        painter.fillRect(pixmap.rect(), gradient)
        
        # Draw border
        painter.setPen(QPen(Qt.darkBlue, 2))
        painter.drawRect(pixmap.rect().adjusted(1, 1, -1, -1))
        
        # Title
        title_font = QFont("Arial", 24, QFont.Bold)
        painter.setFont(title_font)
        painter.setPen(Qt.darkBlue)
        title_rect = QRect(0, 80, pixmap.width(), 40)
        painter.drawText(title_rect, Qt.AlignCenter, AppInfo.APP_NAME)
        
        # Error message
        error_font = QFont("Arial", 10)
        painter.setFont(error_font)
        painter.setPen(Qt.red)
        error_rect = QRect(50, 160, pixmap.width() - 100, 40)
        painter.drawText(error_rect, Qt.AlignCenter | Qt.TextWordWrap, 
                        f"Splash image not found: {splash_image_path}")
        
        painter.end()
    
    # Create splash screen
    splash = QSplashScreen(pixmap)
    splash.setWindowFlags(Qt.WindowStaysOnTopHint | Qt.SplashScreen)
    
    return splash


def check_dependencies():
    """
    Check if all required dependencies are available
    
    Returns:
        tuple: (success: bool, missing_packages: list)
    """
    missing_packages = []
    
    try:
        import PyQt5
    except ImportError:
        missing_packages.append("PyQt5")
    
    try:
        import yaml
    except ImportError:
        missing_packages.append("PyYAML")
    
    return len(missing_packages) == 0, missing_packages


def setup_application() -> QApplication:
    """
    Set up the QApplication with proper configuration
    
    Returns:
        QApplication: Configured application instance
    """
    # Create application
    app = QApplication(sys.argv)
    
    # Set application metadata from central config
    app.setApplicationName(AppInfo.APP_NAME)
    app.setApplicationVersion(AppInfo.APP_VERSION.replace('v', ''))  # Remove 'v' prefix for Qt
    app.setOrganizationName(AppInfo.ORGANIZATION)
    app.setOrganizationDomain(AppInfo.ORGANIZATION_DOMAIN)
    
    # Set application icon (you can replace this with an actual icon file)
    # app.setWindowIcon(QIcon("icon.ico"))
    
    # Set application style
    app.setStyle("Fusion")  # Use Fusion style for better cross-platform appearance
    
    return app


def create_main_window() -> MainWindow:
    """
    Create and configure the main application window
    
    Returns:
        MainWindow: Configured main window instance
    """
    try:
        window = MainWindow()
        
        # Center the window on screen
        screen = QApplication.desktop().screenGeometry()
        window.move(
            (screen.width() - window.width()) // 2,
            (screen.height() - window.height()) // 2
        )
        
        return window
        
    except Exception as e:
        error_message = (f"Failed to create main window:\n{str(e)}\n\n"
                        "Please check that all dependencies are installed correctly.")
        show_scrollable_message(None, "Initialization Error", error_message, "critical")
        raise


def main():
    """
    Main application entry point
    """
    try:
        # Check dependencies first
        deps_ok, missing_deps = check_dependencies()
        if not deps_ok:
            print("Missing required packages:")
            for pkg in missing_deps:
                print(f"  - {pkg}")
            print("\nPlease install missing packages:")
            print("  pip install PyQt5 PyYAML")
            sys.exit(1)
        
        # Set up application
        app = setup_application()
        
        # Create and show splash screen
        splash = create_splash_screen()
        splash.show()
        app.processEvents()  # Process events to show splash immediately
        
        # Show loading message
        splash.showMessage("Initializing application...", Qt.AlignBottom | Qt.AlignCenter, Qt.black)
        app.processEvents()
        
        # Create main window
        main_window = None
        
        def show_loading_config():
            splash.showMessage("Loading configuration...", Qt.AlignBottom | Qt.AlignCenter, Qt.black)
            app.processEvents()
            
        def show_creating_window():
            splash.showMessage("Creating main window...", Qt.AlignBottom | Qt.AlignCenter, Qt.black)
            app.processEvents()
        
        def create_and_show_main_window():
            nonlocal main_window
            try:
                main_window = create_main_window()
                splash.finish(main_window)  # Close splash and show main window
                main_window.show()
                main_window.raise_()
                main_window.activateWindow()
                
                print("Log Masking Tool started successfully")
                
            except Exception as e:
                splash.close()
                show_scrollable_message(
                    None, 
                    "Startup Error", 
                    f"Failed to initialize application:\n{str(e)}",
                    "critical"
                )
                app.quit()
        
        # Set up timers for splash progression
        QTimer.singleShot(1000, show_loading_config)
        QTimer.singleShot(1500, show_creating_window)
        QTimer.singleShot(2000, create_and_show_main_window)
        
        # Start application event loop
        sys.exit(app.exec_())
        
    except KeyboardInterrupt:
        print("\nApplication interrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"Critical error: {str(e)}")
        
        # Try to show error dialog if QApplication exists
        if 'app' in locals():
            error_message = (f"A critical error occurred:\n{str(e)}\n\n"
                           "The application will now exit.")
            show_scrollable_message(None, "Critical Error", error_message, "critical")
        
        sys.exit(1)


# Removed initialize_and_show_main_window function (no longer needed)


# Additional utility functions for debugging and development
def print_system_info():
    """Print system and environment information for debugging"""
    print("System Information:")
    print(f"  Python version: {sys.version}")
    print(f"  Platform: {sys.platform}")
    print(f"  Current directory: {os.getcwd()}")
    print(f"  Script location: {Path(__file__).parent.absolute()}")
    
    try:
        from PyQt5.QtCore import QT_VERSION_STR, PYQT_VERSION_STR
        print(f"  Qt version: {QT_VERSION_STR}")
        print(f"  PyQt version: {PYQT_VERSION_STR}")
    except:
        print("  PyQt version: Not available")


def run_tests():
    """Run basic functionality tests (for development)"""
    print("Running basic tests...")
    
    try:
        # Test config manager
        from config.config_manager import ConfigManager
        config = ConfigManager()
        print("✓ Config manager initialization successful")
        
        # Test masking logic
        from logic.masking_logic import MaskingLogic
        masking = MaskingLogic("hdl_top", [])
        test_line = "Error in hdl_top.cpu.alu.adder.signal_x"
        result, _ = masking.process_line(test_line)
        expected = "Error in hdl_top.*.*.*.signal_x"
        assert expected in result, f"Expected '{expected}' in '{result}'"
        print("✓ Masking logic test successful")
        
        print("All tests passed!")
        return True
        
    except Exception as e:
        print(f"✗ Test failed: {str(e)}")
        return False


if __name__ == "__main__":
    # Parse command line arguments for development features
    if len(sys.argv) > 1:
        if sys.argv[1] == "--test":
            print_system_info()
            success = run_tests()
            sys.exit(0 if success else 1)
        elif sys.argv[1] == "--info":
            print_system_info()
            sys.exit(0)
        elif sys.argv[1] == "--help":
            print(__doc__)
            print("\nCommand line options:")
            print("  --test    Run basic functionality tests")
            print("  --info    Print system information")
            print("  --help    Show this help message")
            sys.exit(0)
    
    # Run main application
    main()