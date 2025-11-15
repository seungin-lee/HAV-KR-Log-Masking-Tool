"""
Application Information Configuration

Central location for all application metadata including name, version,
author information, and other constants used across the application.
"""

class AppInfo:
    """Central application information store"""
    
    # Application metadata
    APP_NAME = "HAV KR Log Masking Tool"
    APP_VERSION = "v1.0.0"
    APP_DESCRIPTION = "A GUI tool for automatically masking sensitive information in log files"
    
    # Author information
    AUTHOR_NAME = "Seungin Lee"
    AUTHOR_EMAIL = "seungin.lee@siemens.com"
    ORGANIZATION = "Siemens"
    ORGANIZATION_DOMAIN = "siemens.com"
    LICENSE = "GPLv3"
    REPOSITORY_URL = "https://github.com/seungin-lee/HAV-KR-Log-Masking-Tool"

    
    # Window settings
    MIN_WINDOW_WIDTH = 1000
    MIN_WINDOW_HEIGHT = 700
    DEFAULT_WINDOW_WIDTH = 1200
    DEFAULT_WINDOW_HEIGHT = 800
    
    # Splash screen settings
    SPLASH_WIDTH = 600
    SPLASH_HEIGHT = 400
    SPLASH_DISPLAY_TIME = 2000  # milliseconds
    
    # File paths
    SPLASH_IMAGE_PATH = "gui/splash.jpg"
    CONFIG_DIR = ".masking_config"
    CONFIG_FILE = "config.json"
    
    @classmethod
    def get_full_title(cls) -> str:
        """Get full application title with version"""
        return f"{cls.APP_NAME} {cls.APP_VERSION}"
    
    @classmethod
    def get_window_title(cls) -> str:
        """Get window title"""
        return cls.APP_NAME
    
    @classmethod
    def get_about_text(cls) -> str:
        """Get about dialog text"""
        return (
            f"{cls.APP_NAME} {cls.APP_VERSION}\n\n"
            f"{cls.APP_DESCRIPTION}\n\n"
            f"Author: {cls.AUTHOR_NAME}\n"
            f"Email: {cls.AUTHOR_EMAIL}\n"
            f"Organization: {cls.ORGANIZATION}\n"
            f"License: {cls.LICENSE}\n"
            f"Repository: {cls.REPOSITORY_URL}\n"
        )
    
    @classmethod
    def get_splash_info(cls) -> dict:
        """Get splash screen information"""
        return {
            'app_name': cls.APP_NAME,
            'version': cls.APP_VERSION,
            'author': cls.AUTHOR_NAME,
            'email': cls.AUTHOR_EMAIL
        }