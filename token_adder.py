import struct
import os
import re
import winreg


class AppInfoV41Editor:
    """Editor for appinfo.vdf version 41+ (0x29)"""
    
    MAGIC_V41 = 0x29  # Version 41
    
    def __init__(self, filepath):
        self.filepath = filepath
        self.magic = None
        self.universe = None
        self.string_table_offset = None
        self.string_table_data = None
        self.apps = []
        self.footer_offset = None
        self.modified_apps = set()
        
    def read_appinfo(self):
        """Reads appinfo.vdf version 41+"""
        with open(self.filepath, 'rb') as f:
            # Read header
            self.magic = struct.unpack('<I', f.read(4))[0]
            self.universe = struct.unpack('<I', f.read(4))[0]
            
            if self.magic < self.MAGIC_V41:
                raise ValueError(f"Unsupported version: 0x{self.magic:08X}")
            
            # Read string table offset
            self.string_table_offset = struct.unpack('<Q', f.read(8))[0]
            
            # Read app entries
            while True:
                start_pos = f.tell()
                app_id_bytes = f.read(4)
                
                if len(app_id_bytes) < 4:
                    break
                    
                app_id = struct.unpack('<I', app_id_bytes)[0]
                
                if app_id == 0:  # End of app list
                    self.footer_offset = start_pos
                    break
                
                app_data = {
                    'app_id': app_id,
                    'offset': start_pos
                }
                
                # Read fields (v41+)
                app_data['size'] = struct.unpack('<I', f.read(4))[0]
                app_data['info_state'] = struct.unpack('<I', f.read(4))[0]
                app_data['last_updated'] = struct.unpack('<I', f.read(4))[0]
                app_data['pics_token'] = struct.unpack('<Q', f.read(8))[0]
                app_data['sha1_hash'] = f.read(20)
                app_data['change_number'] = struct.unpack('<I', f.read(4))[0]
                app_data['binary_sha1'] = f.read(20)
                
                # Calculate VDF data size
                vdf_size = app_data['size'] - 60
                app_data['vdf_data'] = f.read(vdf_size)
                
                self.apps.append(app_data)
            
            # Read string table
            f.seek(self.string_table_offset)
            self.string_table_data = f.read()
    
    def get_app(self, app_id):
        """Gets app data by ID"""
        for app in self.apps:
            if app['app_id'] == app_id:
                return app
        return None
    
    def app_exists(self, app_id):
        """Checks if app exists"""
        return self.get_app(app_id) is not None
    
    def set_token(self, app_id, new_token):
        """Sets new PICS token for existing app"""
        if isinstance(new_token, str):
            new_token = int(new_token)
        
        app = self.get_app(app_id)
        if not app:
            return False
        
        old_token = app['pics_token']
        app['pics_token'] = new_token
        self.modified_apps.add(app_id)
        
        return True
    
    def write_appinfo(self, output_path=None):
        """Writes modified appinfo.vdf"""
        if output_path is None:
            output_path = self.filepath
        
        # Calculate new string table offset
        new_offset = 16  # Header size
        
        # Add size of all app entries
        for app in self.apps:
            new_offset += 4 + 4 + 4 + 4 + 8 + 20 + 4 + 20 + len(app['vdf_data'])
        
        # Add footer (4 bytes for 0x00000000)
        new_offset += 4
        
        with open(output_path, 'wb') as f:
            # Write header
            f.write(struct.pack('<I', self.magic))
            f.write(struct.pack('<I', self.universe))
            f.write(struct.pack('<Q', new_offset))
            
            # Write apps
            for app in self.apps:
                f.write(struct.pack('<I', app['app_id']))
                f.write(struct.pack('<I', app['size']))
                f.write(struct.pack('<I', app['info_state']))
                f.write(struct.pack('<I', app['last_updated']))
                f.write(struct.pack('<Q', app['pics_token']))
                f.write(app['sha1_hash'])
                f.write(struct.pack('<I', app['change_number']))
                f.write(app['binary_sha1'])
                f.write(app['vdf_data'])
            
            # Write footer
            f.write(struct.pack('<I', 0))
            
            # Write string table
            f.write(self.string_table_data)


class LuaParser:
    """Parser for Lua token files"""

    @staticmethod
    def parse_lua_file(filepath):
        """Parses Lua file and extracts app_id and token from addtoken()"""
        tokens = []

        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()

        for line in content.splitlines():
            line = line.strip()

            # Skip full-line comments
            if line.startswith('--'):
                continue

            # Remove inline comments
            if '--' in line:
                line = line.split('--', 1)[0].strip()

            # Look for addtoken
            match = re.search(
                r'addtoken\s*\(\s*(\d+)\s*,\s*["\'](\d+)["\']\s*\)',
                line,
                re.IGNORECASE
            )

            if match:
                app_id = int(match.group(1))
                token = match.group(2)
                tokens.append((app_id, token))

        return tokens


def get_steam_path_from_registry():
    """Gets Steam installation path from Windows registry"""
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam")
        steam_path, _ = winreg.QueryValueEx(key, "SteamPath")
        winreg.CloseKey(key)
        return steam_path.replace('/', '\\')
    except:
        return None