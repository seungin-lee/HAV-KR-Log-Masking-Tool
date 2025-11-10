"""
Message utility functions for enhanced message boxes with scroll support

This module provides enhanced QMessageBox functionality including scrollable
text areas for long messages.
"""

from PyQt5.QtWidgets import (QMessageBox, QScrollArea, QLabel, QVBoxLayout, 
                            QWidget, QTextEdit, QDialog, QDialogButtonBox)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont


class ScrollableMessageBox(QDialog):
    """
    Custom message box with scrollable text area for long messages
    """
    
    def __init__(self, parent=None, title="Message", message="", icon=None, 
                 buttons=QDialogButtonBox.Ok, max_height=400, max_width=600):
        super().__init__(parent)
        
        self.setWindowTitle(title)
        self.setModal(True)
        
        # Set up layout
        layout = QVBoxLayout(self)
        
        # Create scrollable text area
        text_edit = QTextEdit()
        text_edit.setPlainText(message)
        text_edit.setReadOnly(True)
        text_edit.setMaximumHeight(max_height)
        text_edit.setMaximumWidth(max_width)
        text_edit.setMinimumHeight(200)
        text_edit.setMinimumWidth(400)
        
        # Set font to make it more readable
        font = QFont("Consolas", 9)  # Monospace font for better readability
        text_edit.setFont(font)
        
        layout.addWidget(text_edit)
        
        # Add buttons
        button_box = QDialogButtonBox(buttons)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
        
        # Set dialog size
        self.resize(max_width, min(max_height + 100, 500))


def show_scrollable_message(parent, title, message, msg_type="information", 
                          max_height=400, max_width=600):
    """
    Show a message box with scrollable content for long messages
    
    Args:
        parent: Parent widget
        title: Dialog title
        message: Message content
        msg_type: Type of message ('critical', 'warning', 'information')
        max_height: Maximum height of text area
        max_width: Maximum width of text area
    
    Returns:
        QDialog.DialogCode: Result of the dialog
    """
    # For short messages, use standard QMessageBox
    if len(message) < 500 and message.count('\n') < 10:
        if msg_type == "critical":
            QMessageBox.critical(parent, title, message)
        elif msg_type == "warning":
            QMessageBox.warning(parent, title, message)
        elif msg_type == "information":
            QMessageBox.information(parent, title, message)
        return QDialog.Accepted
    
    # For long messages, use scrollable dialog
    dialog = ScrollableMessageBox(
        parent=parent,
        title=title,
        message=message,
        max_height=max_height,
        max_width=max_width
    )
    
    return dialog.exec_()


def show_scrollable_question(parent, title, message, max_height=400, max_width=600):
    """
    Show a question dialog with scrollable content for long messages
    
    Args:
        parent: Parent widget
        title: Dialog title
        message: Message content
        max_height: Maximum height of text area
        max_width: Maximum width of text area
    
    Returns:
        QDialog.DialogCode: Result of the dialog (Accepted/Rejected)
    """
    # For short messages, use standard QMessageBox
    if len(message) < 500 and message.count('\n') < 10:
        reply = QMessageBox.question(parent, title, message, 
                                   QMessageBox.Yes | QMessageBox.No)
        return QDialog.Accepted if reply == QMessageBox.Yes else QDialog.Rejected
    
    # For long messages, use scrollable dialog
    dialog = ScrollableMessageBox(
        parent=parent,
        title=title,
        message=message,
        buttons=QDialogButtonBox.Yes | QDialogButtonBox.No,
        max_height=max_height,
        max_width=max_width
    )
    
    return dialog.exec_()