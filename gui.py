import os
import sys
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QLabel, QPushButton, QLineEdit, 
                             QFileDialog, QTextEdit, QMessageBox, QGroupBox)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QDragEnterEvent, QDropEvent, QFont

from token_adder import AppInfoV41Editor, LuaParser, get_steam_path_from_registry


APP_STYLE = """
QMainWindow, QDialog {
    background-color: #24282f;
    color: #c7d5e0;
}

QLabel {
    color: #c7d5e0;
    font-size: 12px;
}

QLineEdit {
    background-color: #316282;
    border: 1px solid #1a4d6d;
    border-radius: 3px;
    padding: 5px;
    color: #ffffff;
    font-size: 12px;
}

QLineEdit:focus {
    border: 1px solid #4c9cd6;
}

QPushButton {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                stop:0 #5c7e10, stop:1 #4a6609);
    border: 1px solid #3e5a08;
    border-radius: 3px;
    color: #d2e885;
    padding: 8px 15px;
    font-size: 12px;
    font-weight: bold;
}

QPushButton:hover {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                stop:0 #6a9310, stop:1 #587a0c);
}

QPushButton:pressed {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                stop:0 #4a6609, stop:1 #3e5a08);
}

QPushButton:disabled {
    background: #2a3f5f;
    color: #5c7e9f;
    border: 1px solid #1e2e44;
}

QTextEdit {
    background-color: #0e1419;
    border: 1px solid #1a4d6d;
    border-radius: 3px;
    color: #8f98a0;
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 11px;
    padding: 5px;
}

QGroupBox {
    border: 2px solid #1a4d6d;
    border-radius: 5px;
    margin-top: 10px;
    padding-top: 10px;
    font-weight: bold;
    color: #c7d5e0;
}

QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 0 5px;
    color: #d2e885;
}

QScrollBar:vertical {
    background-color: #0e1419;
    width: 12px;
    border-radius: 6px;
}

QScrollBar::handle:vertical {
    background-color: #316282;
    border-radius: 6px;
    min-height: 20px;
}

QScrollBar::handle:vertical:hover {
    background-color: #4c9cd6;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

QScrollBar:horizontal {
    background-color: #0e1419;
    height: 12px;
    border-radius: 6px;
}

QScrollBar::handle:horizontal {
    background-color: #316282;
    border-radius: 6px;
    min-width: 20px;
}

QScrollBar::handle:horizontal:hover {
    background-color: #4c9cd6;
}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}
"""


class DropZone(QLabel):
    """Drop zone for Lua files"""
    fileDropped = pyqtSignal(str)
    
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setAcceptDrops(True)
        self.setAlignment(Qt.AlignCenter)
        self.setStyleSheet("""
            QLabel {
                border: 2px dashed #4c9cd6;
                border-radius: 5px;
                padding: 40px;
                font-size: 14px;
                color: #8f98a0;
                background-color: #16202d;
            }
            QLabel:hover {
                border-color: #6a9310;
                background-color: #1b2838;
            }
        """)
        
    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            if urls and urls[0].toLocalFile().lower().endswith('.lua'):
                event.acceptProposedAction()
                self.setStyleSheet("""
                    QLabel {
                        border: 2px dashed #6a9310;
                        border-radius: 5px;
                        padding: 40px;
                        font-size: 14px;
                        color: #d2e885;
                        background-color: #1b2838;
                    }
                """)
                
    def dragLeaveEvent(self, event):
        self.setStyleSheet("""
            QLabel {
                border: 2px dashed #4c9cd6;
                border-radius: 5px;
                padding: 40px;
                font-size: 14px;
                color: #8f98a0;
                background-color: #16202d;
            }
            QLabel:hover {
                border-color: #6a9310;
                background-color: #1b2838;
            }
        """)
        
    def dropEvent(self, event: QDropEvent):
        files = [u.toLocalFile() for u in event.mimeData().urls()]
        if files and files[0].lower().endswith('.lua'):
            self.fileDropped.emit(files[0])
        self.dragLeaveEvent(event)


class AppInfoEditorGUI(QMainWindow):
    """GUI for AppInfo Token Editor"""
    
    def __init__(self):
        super().__init__()
        self.editor = None
        self.appinfo_path = None
        self.setup_ui()
        self.auto_load_appinfo()
    
    def setup_ui(self):
        """Sets up the user interface"""
        self.setWindowTitle("Steam AppInfo Token Editor")
        self.setMinimumSize(800, 600)
        self.setStyleSheet(APP_STYLE)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout()
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)
        
        # Title
        title = QLabel("STEAM TOKEN ADDER")
        title.setFont(QFont("Arial", 16, QFont.Bold))
        title.setStyleSheet("color: #d2e885; padding: 10px;")
        title.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(title)
        
        # AppInfo.vdf selection
        appinfo_group = QGroupBox("AppInfo.vdf File")
        appinfo_layout = QHBoxLayout()
        
        self.appinfo_input = QLineEdit()
        self.appinfo_input.setPlaceholderText("Select appinfo.vdf file...")
        self.appinfo_input.textChanged.connect(self.on_appinfo_path_changed)
        appinfo_layout.addWidget(self.appinfo_input)
        
        browse_btn = QPushButton("Browse")
        browse_btn.setMaximumWidth(100)
        browse_btn.clicked.connect(self.browse_appinfo)
        appinfo_layout.addWidget(browse_btn)
        
        appinfo_group.setLayout(appinfo_layout)
        main_layout.addWidget(appinfo_group)
        
        # Lua file drop zone
        lua_group = QGroupBox("Lua Token File")
        lua_layout = QVBoxLayout()
        
        self.drop_zone = DropZone("Drag & Drop Lua file here\nor click to browse")
        self.drop_zone.setMinimumHeight(150)
        self.drop_zone.fileDropped.connect(self.process_lua_file)
        self.drop_zone.mousePressEvent = lambda e: self.browse_lua()
        lua_layout.addWidget(self.drop_zone)
        
        lua_group.setLayout(lua_layout)
        main_layout.addWidget(lua_group)
        
        # Manual token entry
        manual_group = QGroupBox("Manual Token Entry")
        manual_layout = QHBoxLayout()
        
        manual_layout.addWidget(QLabel("App ID:"))
        self.manual_appid = QLineEdit()
        self.manual_appid.setPlaceholderText("Enter App ID...")
        self.manual_appid.setMaximumWidth(150)
        manual_layout.addWidget(self.manual_appid)
        
        manual_layout.addWidget(QLabel("Token:"))
        self.manual_token = QLineEdit()
        self.manual_token.setPlaceholderText("Enter token...")
        manual_layout.addWidget(self.manual_token)
        
        add_manual_btn = QPushButton("Add Token")
        add_manual_btn.setMaximumWidth(120)
        add_manual_btn.clicked.connect(self.add_manual_token)
        manual_layout.addWidget(add_manual_btn)
        
        manual_group.setLayout(manual_layout)
        main_layout.addWidget(manual_group)
        
        # Log area
        log_label = QLabel("Log:")
        log_label.setFont(QFont("Arial", 10, QFont.Bold))
        main_layout.addWidget(log_label)
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMinimumHeight(200)
        main_layout.addWidget(self.log_text)
        
        central_widget.setLayout(main_layout)
        
        self.log("Steam Token Adder initialized")
    
    def log(self, message):
        """Adds message to log"""
        self.log_text.append(message)
        self.log_text.verticalScrollBar().setValue(
            self.log_text.verticalScrollBar().maximum()
        )
        QApplication.processEvents()
    
    def auto_load_appinfo(self):
        """Automatically loads appinfo.vdf on startup"""
        steam_path = get_steam_path_from_registry()
        if steam_path:
            appinfo_path = os.path.join(steam_path, "appcache", "appinfo.vdf")
            if os.path.exists(appinfo_path):
                self.appinfo_input.setText(appinfo_path)
                #self.load_appinfo_internal(appinfo_path)
                return
        
        self.log("⚠ Steam installation not found. Please select appinfo.vdf manually.")
    
    def on_appinfo_path_changed(self, text):
        """Called when appinfo path is changed"""
        if text and os.path.exists(text) and text.lower().endswith('.vdf'):
            self.load_appinfo_internal(text)
    
    def browse_appinfo(self):
        """Opens file dialog to select appinfo.vdf"""
        filepath, _ = QFileDialog.getOpenFileName(
            self,
            "Select appinfo.vdf",
            "",
            "VDF files (*.vdf);;All files (*.*)"
        )
        if filepath:
            self.appinfo_input.setText(filepath)
    
    def load_appinfo_internal(self, filepath):
        """Internal method to load appinfo.vdf"""
        try:
            self.log(f"\nLoading {filepath}...")
            self.editor = AppInfoV41Editor(filepath)
            self.editor.read_appinfo()
            self.appinfo_path = filepath
            self.log(f"✓ Loaded {len(self.editor.apps)} apps from appinfo.vdf")
        except Exception as e:
            self.log(f"✗ Error loading appinfo.vdf: {e}")
            self.editor = None
            self.appinfo_path = None
    
    def browse_lua(self):
        """Opens file dialog to select Lua file"""
        filepath, _ = QFileDialog.getOpenFileName(
            self,
            "Select Lua Token File",
            "",
            "Lua files (*.lua);;All files (*.*)"
        )
        if filepath:
            self.process_lua_file(filepath)
    
    def process_lua_file(self, filepath):
        """Processes Lua file and adds tokens"""
        if not self.editor:
            QMessageBox.critical(self, "Error", "Please load appinfo.vdf first!")
            return
        
        try:
            self.log(f"\n{'='*60}")
            self.log(f"Processing Lua file: {os.path.basename(filepath)}")
            self.log(f"{'='*60}")
            
            tokens = LuaParser.parse_lua_file(filepath)
            
            if not tokens:
                self.log("✗ ERROR: No tokens found in Lua file!")
                self.log("This Lua file does not contain any addtoken() entries.")
                self.log("Tokens are required for Steam to recognize the app.")
                
                QMessageBox.critical(
                    self,
                    "No Tokens Found",
                    "No tokens found in the Lua file!\n\n"
                    "This file does not contain any addtoken() entries.\n"
                    "Tokens are required for Steam to recognize the app.\n\n"
                    "Operation cancelled."
                )
                return
            
            self.log(f"Found {len(tokens)} token(s) in Lua file\n")
            
            added = 0
            skipped = 0
            
            for app_id, token in tokens:
                if self.editor.app_exists(app_id):
                    if self.editor.set_token(app_id, token):
                        self.log(f"✓ App {app_id}: Token updated to {token}")
                        added += 1
                    else:
                        self.log(f"✗ App {app_id}: Failed to update token")
                        skipped += 1
                else:
                    self.log(f"⚠ App {app_id}: Not found in appinfo.vdf - skipping")
                    skipped += 1
            
            if added > 0:
                self.editor.write_appinfo()
                self.log(f"\n{'='*60}")
                self.log(f"✓ Successfully updated {added} token(s)")
                if skipped > 0:
                    self.log(f"⚠ Skipped {skipped} token(s)")
                self.log(f"{'='*60}\n")
                QMessageBox.information(
                    self, 
                    "Success", 
                    f"Updated {added} token(s)\n" + (f"Skipped {skipped} token(s)" if skipped > 0 else "")
                )
            else:
                self.log(f"\n✗ No tokens were added")
                QMessageBox.warning(
                    self, 
                    "Warning", 
                    f"No tokens were added.\n{skipped} app(s) not found in appinfo.vdf"
                )
                
        except Exception as e:
            self.log(f"\n✗ Error processing Lua file: {e}")
            QMessageBox.critical(self, "Error", f"Failed to process Lua file:\n{e}")
            import traceback
            self.log(traceback.format_exc())
    
    def add_manual_token(self):
        """Adds token manually"""
        if not self.editor:
            QMessageBox.critical(self, "Error", "Please load appinfo.vdf first!")
            return
        
        try:
            app_id = int(self.manual_appid.text())
            token = self.manual_token.text().strip()
            
            if not token:
                QMessageBox.critical(self, "Error", "Please enter a token")
                return
            
            if not self.editor.app_exists(app_id):
                self.log(f"⚠ App {app_id} not found in appinfo.vdf")
                QMessageBox.critical(
                    self, 
                    "Error", 
                    f"App {app_id} does not exist in appinfo.vdf"
                )
                return
            
            if self.editor.set_token(app_id, token):
                self.editor.write_appinfo()
                self.log(f"✓ App {app_id}: Token updated to {token}")
                QMessageBox.information(self, "Success", f"Token added for App {app_id}")
                
                # Clear fields
                self.manual_appid.clear()
                self.manual_token.clear()
            else:
                self.log(f"✗ Failed to add token for App {app_id}")
                QMessageBox.critical(self, "Error", f"Failed to add token for App {app_id}")
                
        except ValueError:
            QMessageBox.critical(self, "Error", "Please enter a valid App ID (number)")
        except Exception as e:
            self.log(f"✗ Error: {e}")
            QMessageBox.critical(self, "Error", f"Failed to add token:\n{e}")


def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    
    window = AppInfoEditorGUI()
    window.show()
    
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()