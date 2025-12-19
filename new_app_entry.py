import struct
import os

APPINFO_PATH = r"F:\TEST\appcache\appinfo.vdf"

class AppInfoV41Editor:
    """Editor for appinfo.vdf version 41+ (0x29)"""
    
    MAGIC_V41 = 0x29
    
    def __init__(self, filepath):
        self.filepath = filepath
        self.magic = None
        self.universe = None
        self.string_table_offset = None
        self.string_table_data = None
        self.apps = []
        
    def read_appinfo(self):
        """Reads appinfo.vdf version 41+"""
        with open(self.filepath, 'rb') as f:
            self.magic = struct.unpack('<I', f.read(4))[0]
            self.universe = struct.unpack('<I', f.read(4))[0]
            
            if self.magic < self.MAGIC_V41:
                raise ValueError(f"Unsupported version: 0x{self.magic:08X}")
            
            self.string_table_offset = struct.unpack('<Q', f.read(8))[0]
            
            while True:
                start_pos = f.tell()
                
                # Check if we reached string table
                if start_pos >= self.string_table_offset:
                    break
                
                app_id_bytes = f.read(4)
                
                if len(app_id_bytes) < 4:
                    break
                    
                app_id = struct.unpack('<I', app_id_bytes)[0]
                
                if app_id == 0:
                    break
                
                # Read size first to know how much to read
                size_bytes = f.read(4)
                if len(size_bytes) < 4:
                    break
                size = struct.unpack('<I', size_bytes)[0]
                
                # Read rest of header
                info_state_bytes = f.read(4)
                last_updated_bytes = f.read(4)
                pics_token_bytes = f.read(8)
                sha1_hash = f.read(20)
                change_number_bytes = f.read(4)
                binary_sha1 = f.read(20)
                
                # Check if we have all data
                if (len(info_state_bytes) < 4 or 
                    len(last_updated_bytes) < 4 or
                    len(pics_token_bytes) < 8 or
                    len(sha1_hash) < 20 or
                    len(change_number_bytes) < 4 or
                    len(binary_sha1) < 20):
                    break
                
                app_data = {
                    'app_id': app_id,
                    'offset': start_pos,
                    'size': size,
                    'info_state': struct.unpack('<I', info_state_bytes)[0],
                    'last_updated': struct.unpack('<I', last_updated_bytes)[0],
                    'pics_token': struct.unpack('<Q', pics_token_bytes)[0],
                    'sha1_hash': sha1_hash,
                    'change_number': struct.unpack('<I', change_number_bytes)[0],
                    'binary_sha1': binary_sha1
                }
                
                # Read VDF data
                vdf_size = size - 60
                if vdf_size > 0:
                    vdf_data = f.read(vdf_size)
                    if len(vdf_data) < vdf_size:
                        break
                    app_data['vdf_data'] = vdf_data
                else:
                    app_data['vdf_data'] = b''
                
                self.apps.append(app_data)
            
            # Read string table
            f.seek(self.string_table_offset)
            self.string_table_data = f.read()
            
        print(f"Read {len(self.apps)} apps")
    
    def get_app(self, app_id):
        """Gets app data by ID"""
        for app in self.apps:
            if app['app_id'] == app_id:
                return app
        return None
    
    def create_app(self, app_id, token):
        """Creates new app entry with ONLY app_id and token"""
        if isinstance(token, str):
            token = int(token)
        
        if self.get_app(app_id):
            print(f"App {app_id} already exists!")
            return False
        
        # SHA1 hash, should exist or Steam will treat as a junk entry
        sha1_hash = bytes.fromhex('4444444444444444444444444444444444444444')
        
        app_data = {
            'app_id': app_id,
            'offset': -1,
            'size': 60,
            'info_state': 0,
            'last_updated': 0,
            'pics_token': token,
            'sha1_hash': sha1_hash,
            'change_number': 0,
            'binary_sha1': b'\x00' * 20,
            'vdf_data': b''
        } # Steam will populate empty entries
        
        # Insert sorted
        insert_pos = 0
        for i, app in enumerate(self.apps):
            if app['app_id'] > app_id:
                insert_pos = i
                break
            insert_pos = i + 1
        
        self.apps.insert(insert_pos, app_data)
        
        print(f"Created: App {app_id} | Token {token} | SHA1: {sha1_hash.hex()}")
        return True
    
    def write_appinfo(self, output_path=None):
        """Writes modified appinfo.vdf"""
        if output_path is None:
            output_path = self.filepath
        
        # Calculate string table offset
        new_offset = 16
        for app in self.apps:
            new_offset += 4 + 4 + 4 + 4 + 8 + 20 + 4 + 20 + len(app['vdf_data'])
        new_offset += 4
        
        with open(output_path, 'wb') as f:
            # Header
            f.write(struct.pack('<I', self.magic))
            f.write(struct.pack('<I', self.universe))
            f.write(struct.pack('<Q', new_offset))
            
            # Apps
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
            
            # Footer
            f.write(struct.pack('<I', 0))
            f.write(self.string_table_data)
        
        print(f"Saved!")

def main():
    print("New App Entry With Token")
    print("="*50)
    
    if not os.path.exists(APPINFO_PATH):
        print(f"File not found: {APPINFO_PATH}")
        return
    
    try:
        editor = AppInfoV41Editor(APPINFO_PATH)
        editor.read_appinfo()
        
        print("\n" + "="*50)
        
        app_id = int(input("App ID: "))
        token = int(input("Token: "))
        
        if editor.create_app(app_id, token):
            editor.write_appinfo()
            print("\n✓ DONE!")
    
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    main()