"""Check the Git index, not the untracked workstation. No network and no writes."""
from pathlib import Path, PurePosixPath
import json
import re
import subprocess as sp
import io

ROOT = Path(__file__).resolve().parents[1]
MiB = 1024 * 1024
PROXIES = {'film/rain-preview.mp4', 'film-study/night/hall-preview.mp4'}
EXCLUDE = {'private', '.local', '.git', '.codex', 'node_modules', '__pycache__',
           'work', 'versions', 'reports', 'renders', 'restored', '.venv', '.aws'}
AUDIO = set('wav mp3 aac m4a flac ogg aif aiff wma opus ncm m4b ac3'.split())
VIDEO = set('mp4 m4v mov mkv avi mpg mpeg webm mxf wmv ts m2ts'.split())
LOCAL = set('pem pfx key p12 exe dll zip 7z rar db sqlite pyc npz npy exr'.split())
PRIVATE = re.compile(rb'(?i)(?:[a-z]:[\\/]+users[\\/]+[^\\/\s]+|/(?:home|Users)/[a-z0-9_.-]+/|'
                     rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|'
                     rb'gh[pousr]_[a-z0-9]{32,}|github_pat_[a-z0-9_]{30,}|'
                     rb'sk-(?:proj-)?[a-z0-9_-]{32,}|https?://[^\s/:]+:[^\s/@]+@)')


def git(*args):
    return sp.check_output(['git', '-c', 'safe.directory='+ROOT.as_posix(), *args], cwd=ROOT)


def check(path, size, blocked, data=None):
    p = PurePosixPath(path.lower())
    ext = p.suffix[1:]
    if str(p) in blocked or set(p.parts) & EXCLUDE:
        return 'private or generated path'
    if p.parts[0] == 'output' and path != 'output/offline-mix.cjs':
        return 'runtime or cache'
    if p.name.startswith(('.env', 'credentials.', 'secrets.')) or ext in LOCAL | AUDIO:
        return 'sensitive file, recording or build artifact'
    if ext in VIDEO and (path not in PROXIES or size > 5*MiB):
        return 'video outside the reviewed preview list or above 5 MiB'
    if '.blend' in p.name and not p.name.endswith('.portable.blend'):
        return 'workstation Blender file'
    if size > 12*MiB:
        return 'over 12 MiB, review and prepare a portable copy'
    if data is not None:
        if data.startswith(b'version https://git-lfs.github.com/spec/v1'):
            return 'unexpected external media pointer'
        local = (str(ROOT), ROOT.as_posix(), str(Path.home()), Path.home().as_posix())
        if PRIVATE.search(data) or any(s.encode() in data for s in local if len(s) > 4):
            return 'possible credential or local account path'
    return None


def main():
    if not (ROOT/'.git').exists():
        raise SystemExit('Run this in a project checkout.')
    catalog = json.loads(git('show', ':studio/catalog.json'))
    blocked = {f.lower() for item in catalog['modules'].values()
               if item.get('scope') == 'private' for f in item['files']}
    blocked.update({'使用说明.md', '制作验收.md'})
    entries = git('ls-files', '--stage', '-z').decode('utf-8').strip('\0').split('\0')
    records = {}
    for item in entries:
        meta, path = item.split('\t', 1)
        mode, oid, stage = meta.split()
        if stage != '0' or mode not in ('100644', '100755'):
            raise SystemExit('Unmerged path, submodule or link: ' + path)
        records[path] = oid
    sizes = sp.check_output(['git', '-c', 'safe.directory='+ROOT.as_posix(),
                             'cat-file', '--batch-check=%(objectsize)'], cwd=ROOT,
                            input=('\n'.join(records.values())+'\n').encode()).splitlines()
    errors, texts = [], {}
    for path, size in zip(records, map(int, sizes), strict=True):
        issue = check(path, size, blocked)
        if not issue and Path(path).suffix.lower() not in {'.blend','.mp4'}:
            texts[path] = records[path]
        if issue:
            errors.append(f'{path}  {issue}')
    if texts:
        stream = io.BytesIO(sp.check_output(
            ['git', '-c', 'safe.directory='+ROOT.as_posix(), 'cat-file', '--batch'], cwd=ROOT,
            input=('\n'.join(texts.values())+'\n').encode()))
        for path, expected in texts.items():
            oid, kind, size = stream.readline().split()
            if kind != b'blob' or oid.decode() != expected:
                raise SystemExit('Unexpected Git object for ' + path)
            data = stream.read(int(size))
            if len(data) != int(size) or stream.read(1) != b'\n':
                raise SystemExit('Incomplete content for ' + path)
            issue = check(path, len(data), blocked, data)
            if issue:
                errors.append(f'{path}  {issue}')
    for path in sorted((PROXIES | {'README.md','AGENTS.md','docs/HANDOFF.md','docs/IDEAS.md'}) - records.keys()):
        errors.append('missing handoff file  ' + path)
    if errors:
        raise SystemExit('\n'.join(errors))
    print(f'Checked {len(records)} staged files, {sum(map(int,sizes))/MiB:.2f} MiB. Review the diff before pushing.')


if __name__ == '__main__':
    main()
