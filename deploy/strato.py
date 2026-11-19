"""Build and deploy the static site to Strato over SFTP, without remote shell access."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat
import subprocess
import sys
import tempfile
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from generator.build import build


def read_env(path):
    """Read literal KEY=value pairs without shell execution or interpolation."""
    result = {}
    if not path.exists():
        return result
    for number, line in enumerate(path.read_text().splitlines(), 1):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        key, separator, value = line.partition('=')
        key, value = key.strip(), value.strip()
        if not separator or not key.isidentifier():
            raise ValueError(f'{path.name}: invalid setting on line {number}')
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        result[key] = value
    return result


def config():
    values = {**read_env(ROOT / '.env'), **os.environ}
    keys = ('HOST', 'PORT', 'USER', 'PASSWORD', 'DIR')
    settings = {key.lower(): values.get('PRAXIS_SFTP_' + key, '') for key in keys}
    missing = [key for key in keys if not settings[key.lower()]]
    if missing:
        raise ValueError('Complete .env: ' + ', '.join('PRAXIS_SFTP_' + key for key in missing))
    settings['port'] = int(settings['port'])
    if not 1 <= settings['port'] <= 65535:
        raise ValueError('PRAXIS_SFTP_PORT must be between 1 and 65535')
    return settings


def digest(stream):
    result = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024 * 1024), b''):
        result.update(chunk)
    return result.hexdigest()


def remote_stat(sftp, path):
    try:
        return sftp.lstat(path)
    except FileNotFoundError:
        return None


def upload(sftp, source, remote, backup):
    """Verify staged uploads before activation; preserve replaced files locally."""
    if remote_stat(sftp, remote) is None:
        target = PurePosixPath(remote)
        try:
            sftp.mkdir(remote, mode=0o755)
        except FileNotFoundError as error:
            raise ValueError(f'SFTP parent directory does not exist: {target.parent}') from error
    remote = sftp.normalize(remote)
    if not stat.S_ISDIR(sftp.stat(remote).st_mode):
        raise ValueError(f'SFTP destination must be a directory: {remote}')
    backup.mkdir(parents=True, exist_ok=False)
    lock = str(PurePosixPath(remote) / '.praxis-deploy-lock')
    sftp.mkdir(lock)  # Exclusive creation prevents concurrent deployments.
    staged = []
    release = uuid.uuid4().hex
    manifest = {'remote': remote, 'files': {}, 'activated': [], 'complete': False}

    def save_manifest():
        (backup / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')

    try:
        files = sorted((p for p in source.rglob('*') if p.is_file()),
                       key=lambda p: (p.suffix == '.html', p == source / 'index.html', str(p)))
        for local in files:
            relative = local.relative_to(source).as_posix()
            parent = PurePosixPath(remote)
            for part in PurePosixPath(relative).parts[:-1]:
                parent /= part
                info = remote_stat(sftp, str(parent))
                if info is None:
                    sftp.mkdir(str(parent), mode=0o755)
                elif not stat.S_ISDIR(info.st_mode):
                    raise ValueError(f'Refusing non-directory or symbolic link: {parent}')
            destination = str(PurePosixPath(remote) / relative)
            info = remote_stat(sftp, destination)
            manifest['files'][relative] = {'existed': info is not None}
            if info is not None:
                if not stat.S_ISREG(info.st_mode):
                    raise ValueError(f'Refusing to replace non-regular file: {relative}')
                old = backup / 'site' / relative
                old.parent.mkdir(parents=True, exist_ok=True)
                sftp.get(destination, str(old))
            with local.open('rb') as stream:
                expected = digest(stream)
            temporary = str(parent / ('.' + local.name + '.' + release + '.upload'))
            staged.append((temporary, destination, relative, expected))
            sftp.put(str(local), temporary)
            sftp.chmod(temporary, 0o644)
            with sftp.open(temporary, 'rb') as stream:
                if digest(stream) != expected:
                    raise ValueError(f'Upload verification failed: {relative}')
        save_manifest()
        for temporary, destination, relative, expected in staged:
            # OpenSSH extension: atomically overwrite a single file without deleting it first.
            sftp.posix_rename(temporary, destination)
            manifest['activated'].append(relative)
            save_manifest()
            with sftp.open(destination, 'rb') as stream:
                if digest(stream) != expected:
                    raise ValueError(f'Published file verification failed: {relative}')
        manifest['complete'] = True
    finally:
        # Cleanup must run even if the local manifest cannot be written.
        try:
            save_manifest()
        finally:
            for temporary, *_ in staged:
                try:
                    sftp.remove(temporary)
                except FileNotFoundError:
                    pass
                except OSError:
                    print('Warning: a temporary upload could not be removed.', file=sys.stderr)
            try:
                sftp.rmdir(lock)
            except OSError:
                print('Warning: check remote state before removing .praxis-deploy-lock.', file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Build and test locally without SFTP')
    args = parser.parse_args()
    subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests'], cwd=ROOT, check=True)
    with tempfile.TemporaryDirectory(prefix='praxis-deploy-') as work:
        source = build(Path(work) / 'site')
        if args.check:
            print('Local checks passed. No connection to Strato.')
            return
        settings = config()
        try:
            import paramiko
        except ImportError:
            raise ValueError('Install dependencies: .venv/bin/pip install -r requirements-deploy.txt')
        backup = ROOT / 'output/deploy-backups' / (datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ-') + uuid.uuid4().hex[:8])
        with paramiko.SSHClient() as client:
            client.load_system_host_keys()
            client.load_host_keys(str(ROOT / 'deploy/strato_known_hosts'))
            client.set_missing_host_key_policy(paramiko.RejectPolicy())
            print(f"Connecting to {settings['host']}:{settings['port']} as {settings['user']}…")
            client.connect(settings['host'], port=settings['port'], username=settings['user'],
                           password=settings['password'], look_for_keys=False, allow_agent=False,
                           timeout=20, auth_timeout=20, banner_timeout=20)
            with client.open_sftp() as sftp:
                sftp.get_channel().settimeout(60)
                print(f"Destination: {settings['dir']}. Local backup: {backup}")
                upload(sftp, source, settings['dir'], backup)
        print('Deployed to Strato. All uploaded files verified via SFTP.')


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print(f'Deployment failed: {type(error).__name__}: {error}', file=sys.stderr)
        sys.exit(1)
