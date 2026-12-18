"""Isolated deployment checks. All repositories and web roots are temporary fixtures."""
import contextlib
import hashlib
import importlib.util
import io
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from zipfile import ZipFile

spec = importlib.util.spec_from_file_location('deployment', pathlib.Path(__file__).with_name('deploy-hostinger.py'))
deployment = importlib.util.module_from_spec(spec)
spec.loader.exec_module(deployment)


class DeploymentChecks(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='dennis-deploy-test-')
        self.addCleanup(self.temporary.cleanup)
        self.root = pathlib.Path(self.temporary.name).resolve()
        self.origin = self.root / 'fixture-repository'
        self.origin.mkdir()
        self.web = self.root / 'public_html'
        self.web.mkdir()
        (self.web / 'index.html').write_text('ORIGINAL SITE')
        self.source = self.root / 'dennis-deploy'
        self.stage = self.root / '.dennis-release-stage'
        self.git(['init', '-b', 'gh-pages'], self.origin)
        self.git(['config', 'user.name', 'Deployment Test Fixture'], self.origin)
        self.git(['config', 'user.email', 'fixture@example.test'], self.origin)
        self.patches = mock.patch.multiple(deployment, ROOT=self.root, SOURCE=self.source, TARGET=self.web, STAGE=self.stage)
        self.patches.start()
        self.addCleanup(self.patches.stop)

    @staticmethod
    def git(arguments, cwd):
        return subprocess.check_output(['git', '-C', str(cwd)] + arguments, universal_newlines=True, stderr=subprocess.DEVNULL).strip()

    def release(self, invalid_hash=False, traversal=False):
        files = {'index.html': b'<title>New site</title>https://dennisrosspublications.com', '_next/static/test.js': b'/* static fixture */'}
        if traversal:
            files['../escaped.txt'] = b'REFUSE'
        manifest = {'siteUrl': deployment.NEW_ORIGIN, 'sourceCommit': 'a' * 40, 'files': [{'path': name, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()} for name, data in files.items()]}
        if invalid_hash:
            manifest['files'][0]['sha256'] = '0' * 64
        package = self.origin / deployment.PACKAGE_PATH
        package.parent.mkdir(parents=True, exist_ok=True)
        with ZipFile(package, 'w') as archive:
            for name, content in files.items():
                archive.writestr(name, content)
            archive.writestr('release-manifest.json', json.dumps(manifest))
        self.git(['add', '.'], self.origin)
        self.git(['commit', '-qm', 'Build test-only release'], self.origin)
        revision = self.git(['rev-parse', 'HEAD'], self.origin)
        self.git(['clone', '--quiet', str(self.origin), str(self.source)], self.root)
        return revision, hashlib.sha256(package.read_bytes()).hexdigest()

    def deploy(self, revision, checksum):
        with mock.patch.object(sys, 'argv', ['deploy-hostinger.py', '--expected-revision', revision, '--expected-sha256', checksum]), contextlib.redirect_stdout(io.StringIO()):
            deployment.main()

    def unchanged(self):
        self.assertEqual((self.web / 'index.html').read_text(), 'ORIGINAL SITE')
        self.assertFalse((self.root / 'escaped.txt').exists())

    def test_success_preserves_backup(self):
        self.deploy(*self.release())
        self.assertIn('New site', (self.web / 'index.html').read_text())
        backups = list(self.root.glob('public_html.backup-*'))
        self.assertEqual(len(backups), 1)
        self.assertEqual((backups[0] / 'index.html').read_text(), 'ORIGINAL SITE')
        self.assertEqual((self.web / 'index.html').stat().st_mode & 0o777, 0o644)

    def test_rejects_changed_release_revision(self):
        _, checksum = self.release()
        with self.assertRaises(SystemExit):
            self.deploy('b' * 40, checksum)
        self.unchanged()

    def test_rejects_package_checksum_mismatch(self):
        revision, _ = self.release()
        with self.assertRaises(SystemExit):
            self.deploy(revision, '0' * 64)
        self.unchanged()

    def test_rejects_file_checksum_mismatch(self):
        with self.assertRaises(SystemExit):
            self.deploy(*self.release(invalid_hash=True))
        self.unchanged()

    def test_rejects_path_traversal(self):
        with self.assertRaises(SystemExit):
            self.deploy(*self.release(traversal=True))
        self.unchanged()

    def test_restores_previous_site_if_promotion_fails(self):
        revision, checksum = self.release()
        original_rename = pathlib.Path.rename
        stage = self.stage

        def rename(path, target):
            if path == stage:
                raise OSError('Simulated promotion failure')
            return original_rename(path, target)

        with mock.patch.object(pathlib.Path, 'rename', rename), self.assertRaises(OSError):
            self.deploy(revision, checksum)
        self.unchanged()


if __name__ == '__main__':
    unittest.main(verbosity=2)
