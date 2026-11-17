"""Start frozen apps using isolated, disposable data; never install into a user profile."""
from pathlib import Path
import tempfile,subprocess,json,os
ROOT=Path(__file__).resolve().parents[1]
if __name__=='__main__':
    config=json.loads((ROOT/'release-config.json').read_text());app=config['asset_prefix']
    report=ROOT/'release/startup-check.json';report.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=app+'-startup-') as directory:
        scratch=Path(directory);result_file=scratch/'result.json'
        env=dict(os.environ,PYTHONUTF8='1',QT_QPA_PLATFORM='offscreen',LOCALAPPDATA=str(scratch/'profile'))
        if app!='PlaylistStudio':raise SystemExit('Unexpected build application')
        command=[ROOT/'dist/PlaylistStudio/PlaylistStudio.exe','--data-dir',scratch/'data','--smoke-test',result_file]
        result=subprocess.run([str(x) for x in command],cwd=scratch,env=env,timeout=120,capture_output=True,text=True,encoding='utf-8',errors='replace')
        if result.returncode or not result_file.is_file():raise SystemExit('Frozen application startup check failed')
        data=json.loads(result_file.read_text(encoding='utf-8'))
        passed=data.get('status')=='ok' and data.get('version')==config['version']
        if not passed:raise SystemExit('Frozen startup report did not pass the required checks')
        # Public-safe evidence excludes local paths, user settings and logs.
        report.write_text(json.dumps(dict(app=app,version=config['version'],commit=os.environ.get('GITHUB_SHA','local-unverified'),isolated_startup=True),indent=2)+'\n')
        print(app,'isolated frozen startup passed')
