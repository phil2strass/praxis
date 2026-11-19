from pathlib import Path
import json
import shutil
import tempfile
import unittest
from unittest.mock import patch

from deploy.strato import config, read_env, upload


class LocalSFTP:
    """Filesystem-backed protocol double, including failed and corrupt transfers."""
    def __init__(self, corrupt=False, fail_rename=False):
        self.corrupt = corrupt
        self.fail_rename = fail_rename
        self.activated = []

    def normalize(self, path): return str(Path(path).resolve())
    def stat(self, path): return Path(path).stat()
    def lstat(self, path): return Path(path).lstat()
    def mkdir(self, path, mode=0o755): Path(path).mkdir(mode=mode)
    def chmod(self, path, mode): Path(path).chmod(mode)
    def get(self, remote, local): shutil.copyfile(remote, local)
    def open(self, path, mode): return open(path, mode)
    def remove(self, path): Path(path).unlink()
    def rmdir(self, path): Path(path).rmdir()

    def put(self, local, remote):
        shutil.copyfile(local, remote)
        if self.corrupt:
            Path(remote).write_bytes(b'corrupt transfer')

    def posix_rename(self, source, target):
        if self.fail_rename and self.activated:
            raise OSError('Simulated connection failure')
        Path(source).replace(target)
        self.activated.append(target)


class DeploymentTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.source = self.base / 'build'
        self.remote = self.base / 'remote'
        self.backup = self.base / 'backup'
        self.source.mkdir()
        self.remote.mkdir()
        (self.source / 'index.html').write_text('new page')
        (self.source / 'assets').mkdir()
        (self.source / 'assets/style.css').write_text('new css')
        (self.remote / 'index.html').write_text('old page')
        (self.remote / 'unrelated.txt').write_text('keep me')

    def test_upload_verifies_and_preserves_previous_files(self):
        sftp = LocalSFTP()
        upload(sftp, self.source, str(self.remote), self.backup)
        self.assertEqual((self.remote / 'index.html').read_text(), 'new page')
        self.assertEqual((self.backup / 'site/index.html').read_text(), 'old page')
        self.assertEqual((self.remote / 'unrelated.txt').read_text(), 'keep me')
        manifest = json.loads((self.backup / 'manifest.json').read_text())
        self.assertTrue(manifest['complete'])
        self.assertFalse(manifest['files']['assets/style.css']['existed'])
        self.assertEqual(manifest['activated'][-1], 'index.html')
        self.assertFalse(list(self.remote.rglob('*.upload')))
        self.assertFalse((self.remote / '.praxis-deploy-lock').exists())

    def test_corrupt_transfer_never_activates(self):
        sftp = LocalSFTP(corrupt=True)
        with self.assertRaisesRegex(ValueError, 'verification failed'):
            upload(sftp, self.source, str(self.remote), self.backup)
        self.assertEqual((self.remote / 'index.html').read_text(), 'old page')
        self.assertEqual(sftp.activated, [])
        self.assertFalse(list(self.remote.rglob('*.upload')))
        self.assertFalse((self.remote / '.praxis-deploy-lock').exists())

    def test_creates_missing_destination(self):
        target = self.remote / 'praxis'
        upload(LocalSFTP(), self.source, str(target), self.backup)
        self.assertEqual((target / 'index.html').read_text(), 'new page')

    def test_partial_activation_is_recorded_and_backups_survive(self):
        with self.assertRaises(OSError):
            upload(LocalSFTP(fail_rename=True), self.source, str(self.remote), self.backup)
        manifest = json.loads((self.backup / 'manifest.json').read_text())
        self.assertFalse(manifest['complete'])
        self.assertEqual(manifest['activated'], ['assets/style.css'])
        self.assertEqual((self.backup / 'site/index.html').read_text(), 'old page')
        self.assertEqual((self.remote / 'index.html').read_text(), 'old page')
        self.assertFalse(list(self.remote.rglob('*.upload')))

    def test_existing_lock_prevents_mutation(self):
        (self.remote / '.praxis-deploy-lock').mkdir()
        with self.assertRaises(FileExistsError):
            upload(LocalSFTP(), self.source, str(self.remote), self.backup)
        self.assertEqual((self.remote / 'index.html').read_text(), 'old page')
        self.assertTrue((self.remote / '.praxis-deploy-lock').exists())

    def test_symbolic_link_cannot_redirect_upload(self):
        outside = self.base / 'outside'
        outside.mkdir()
        (self.remote / 'assets').symlink_to(outside, target_is_directory=True)
        with self.assertRaises(ValueError):
            upload(LocalSFTP(), self.source, str(self.remote), self.backup)
        self.assertEqual(list(outside.iterdir()), [])

    def test_password_is_literal_and_never_executed(self):
        env = self.base / '.env'
        secret = "a#b=c$HOME$(touch /tmp/should-not-exist)`command`"
        env.write_text('# Comment\nPRAXIS_SFTP_PASSWORD=' + secret + '\nQUOTED=" with spaces "\n')
        self.assertEqual(read_env(env)['PRAXIS_SFTP_PASSWORD'], secret)
        self.assertEqual(read_env(env)['QUOTED'], ' with spaces ')

    def test_missing_destination_is_rejected(self):
        with patch('deploy.strato.read_env', return_value={}), patch.dict('os.environ', {
            'PRAXIS_SFTP_HOST': 'example.invalid', 'PRAXIS_SFTP_PORT': '22',
            'PRAXIS_SFTP_USER': 'user', 'PRAXIS_SFTP_PASSWORD': 'secret',
        }, clear=True):
            with self.assertRaisesRegex(ValueError, 'PRAXIS_SFTP_DIR'):
                config()


if __name__ == '__main__':
    unittest.main()
