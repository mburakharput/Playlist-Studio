"""Build a single distribution containing the executable and editable sources."""
from pathlib import Path
import argparse
import shutil
import zipfile
import json
import hashlib


def package(executable, destination):
    source=Path(__file__).resolve().parent
    executable=Path(executable).resolve();destination=Path(destination).resolve()
    target=destination/'Playlist_Studio_v4.3'
    target.mkdir(parents=True,exist_ok=True)
    code=target/'kaynak_kod';code.mkdir(exist_ok=True)
    for path in source.rglob('*'):
        if not path.is_file() or any(part in ('__pycache__','.venv','dist','build') for part in path.relative_to(source).parts):continue
        if path.suffix in ('.sqlite3','.dpapi','.pyc'):continue
        dest=code/path.relative_to(source);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,dest)
    shutil.copy2(executable,target/'PlaylistStudio.exe')
    shutil.copy2(source/'PAKET_KILAVUZU.md',target/'BENI_OKU.md')
    (target/'KAYNAKLA_CALISTIR.bat').write_text('@echo off\ncd /d "%~dp0kaynak_kod"\ncall BASLAT.bat\n',encoding='ascii')
    (target/'YENIDEN_DERLE.bat').write_text('@echo off\ncd /d "%~dp0kaynak_kod"\ncall DERLE.bat\n',encoding='ascii')
    manifest={'version':'4.3.0','executable_sha256':hashlib.sha256(executable.read_bytes()).hexdigest(),'source_sha256':{p.relative_to(code).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in code.rglob('*') if p.is_file()}}
    (target/'PAKET_BILGISI.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    archive=destination/'Playlist_Studio_v4.3_Birlesik.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for p in target.rglob('*'):
            if p.is_file():z.write(p,target.name+'/'+p.relative_to(target).as_posix())
    with zipfile.ZipFile(archive) as z:
        if z.testzip():raise RuntimeError('Paket bütünlük kontrolü başarısız.')
        for required in ('PlaylistStudio.exe','kaynak_kod/app.py','kaynak_kod/ui.py','kaynak_kod/tests/test_ui.py','YENIDEN_DERLE.bat'):
            if target.name+'/'+required not in z.namelist():raise RuntimeError('Eksik paket dosyası: '+required)
    return archive


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('exe');parser.add_argument('destination');args=parser.parse_args()
    print(package(args.exe,args.destination))
