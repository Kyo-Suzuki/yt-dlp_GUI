import json
import os
import subprocess
import sys

def create_version_info():
    """version.json から PyInstaller 用のメタデータを生成"""
    with open('version.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    version = data['version']
    ver_tuple = tuple(map(int, (version.split('.') + ['0', '0', '0'])[:4]))
    ver_str = version
    company = data['company']
    copyright = data['copyright']
    description = data['description']

    info = f"""
VSVersionInfo(
  ffi=FixedFileInfo(
    filevers={ver_tuple},
    prodvers={ver_tuple},
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)
    ),
  kids=[
    StringFileInfo(
      [
      StringTable(
        '040904B0',
        [StringStruct('CompanyName', r'{company}'),
        StringStruct('FileDescription', r'{description}'),
        StringStruct('FileVersion', r'{ver_str}'),
        StringStruct('InternalName', 'yt-dlp-gui'),
        StringStruct('LegalCopyright', r'{copyright}'),
        StringStruct('OriginalFilename', 'yt-dlp-gui.exe'),
        StringStruct('ProductName', r'{description}'),
        StringStruct('ProductVersion', r'{ver_str}')])
      ]), 
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"""
    vinfo_path = os.path.join('build', 'version_info.txt')
    with open(vinfo_path, 'w', encoding='utf-8') as f:
        f.write(info.strip())
    print(f"{vinfo_path} generated.")

def build():
    # 0. build フォルダの作成
    if not os.path.exists('build'):
        os.makedirs('build')

    # 1. メタデータ生成 (build フォルダ内に配置)
    create_version_info()
    
    # 2. PyInstaller コマンド構築
    vinfo_abs = os.path.abspath(os.path.join('build', 'version_info.txt'))
    vjson_abs = os.path.abspath('version.json')
    vicon_abs = os.path.abspath(os.path.join('icon', 'icon.ico'))
    
    cmd = [
        sys.executable, '-m', 'PyInstaller',
        '--onefile',
        '--windowed',
        f'--icon={vicon_abs}',
        f'--add-data={vjson_abs};.',
        f'--add-data={os.path.abspath("icon")};icon',
        f'--version-file={vinfo_abs}',
        '--distpath=dist/yt-dlp_gui',
        '--specpath=build',
        '--workpath=build',
        '--name=yt-dlp_gui',
        '--clean',
        'yt-dlp-gui.py'
    ]
    
    print(f"Building version {json.load(open('version.json'))['version']}...")
    try:
        subprocess.run(cmd, check=True)
        print("\nBuild successful! Check the 'dist/yt-dlp_gui' folder.")
    except subprocess.CalledProcessError:
        print("\nBuild failed. Make sure pyinstaller is installed.")

if __name__ == '__main__':
    build()
