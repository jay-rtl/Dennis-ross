#!/usr/bin/env python3
"""Deploy the Hostinger ZIP packaged by the Dennis Ross publishing workflow.

Run from the authorized Hostinger SSH account. Requires only Python 3.6+
and git, already confirmed installed. This script never asks for credentials.
"""
import argparse
import datetime
import hashlib
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

HOME = pathlib.Path.home()
ROOT = HOME / "domains" / "dennisrosspublications.com"
SOURCE = ROOT / "dennis-deploy"
TARGET = ROOT / "public_html"
STAGE = ROOT / ".dennis-release-stage"
NEW_ORIGIN = "https://dennisrosspublications.com"
PACKAGE_PATH = "downloads/dennisross-hostinger-ready.zip"
PREFIX = "[Dennis Ross deploy]"

def fail(message):
    sys.exit("{} ERROR: {}".format(PREFIX, message))

def run(args):
    subprocess.check_call(args)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--expected-revision', help='Require this exact gh-pages commit')
    parser.add_argument('--expected-sha256', help='Require this exact release ZIP checksum')
    args = parser.parse_args()
    if args.expected_revision and not re.fullmatch(r'[0-9a-f]{40}', args.expected_revision):
        fail('Expected revision must be a full Git commit SHA.')
    if args.expected_sha256 and not re.fullmatch(r'[0-9a-f]{64}', args.expected_sha256):
        fail('Expected checksum must be a SHA-256 hex digest.')
    if not ROOT.is_dir() or not SOURCE.is_dir():
        fail("Expected Hostinger domain or dennis-deploy folder is missing.")
    if not (SOURCE / ".git").is_dir():
        fail("Existing dennis-deploy folder is not a Git checkout.")
    if not TARGET.is_dir():
        fail("The site's public_html directory is missing.")
    if TARGET.is_symlink() or ROOT.resolve() != ROOT or SOURCE.is_symlink():
        fail('Refusing deployment through an unexpected symbolic link.')
    if STAGE.exists():
        fail("A prior staging folder exists: {}".format(STAGE))
    print("{} Fetching the packaged Hostinger release...".format(PREFIX))
    run(["git", "-C", str(SOURCE), "fetch", "--depth=1", "origin", "gh-pages"])
    revision = subprocess.check_output(['git', '-C', str(SOURCE), 'rev-parse', 'FETCH_HEAD'], universal_newlines=True).strip()
    if args.expected_revision and revision != args.expected_revision:
        fail('GitHub release changed; inspect the new revision before deploying.')
    with tempfile.TemporaryFile() as package:
        subprocess.check_call(
            ["git", "-C", str(SOURCE), "show", "FETCH_HEAD:" + PACKAGE_PATH],
            stdout=package,
        )
        package.seek(0)
        if args.expected_sha256:
            digest = hashlib.sha256()
            for chunk in iter(lambda: package.read(1024 * 1024), b''):
                digest.update(chunk)
            if digest.hexdigest() != args.expected_sha256:
                fail('GitHub package checksum does not match the verified release.')
            package.seek(0)
        with zipfile.ZipFile(package) as archive:
            names = archive.namelist()
            if len(names) != len(set(names)) or len(names) > 5000:
                fail('Duplicate paths or excessive entries in Hostinger package.')
            if sum(item.file_size for item in archive.infolist()) > 512 * 1024 * 1024:
                fail('Hostinger package exceeds the release size limit.')
            for item in archive.infolist():
                if ((item.external_attr >> 16) & 0o170000) == 0o120000:
                    fail('Symbolic links are not permitted in the release.')
            for name in names:
                path = pathlib.PurePosixPath(name)
                if path.is_absolute() or ".." in path.parts or "\\" in name or any(part in {'.git', '.env'} for part in path.parts):
                    fail("Unexpected path in Hostinger package.")
            if "index.html" not in names or not any(name.startswith("_next/") for name in names):
                fail("The Hostinger package has no index.html or Next.js assets.")
            index = archive.read("index.html")
            if b"/Dennis-ross" in index or NEW_ORIGIN.encode("utf-8") not in index:
                fail("The package does not target the production domain.")
            manifest = None
            if 'release-manifest.json' in names:
                manifest = json.loads(archive.read('release-manifest.json'))
                if manifest.get('siteUrl') != NEW_ORIGIN or not re.fullmatch(r'[0-9a-f]{40}', manifest.get('sourceCommit', '')):
                    fail('Unexpected release provenance or production domain.')
                expected = {item['path']: item for item in manifest['files']}
                actual = {item.filename for item in archive.infolist() if not item.is_dir()} - {'release-manifest.json'}
                if set(expected) != actual:
                    fail('Release manifest does not match the package file list.')
                for name, entry in expected.items():
                    content = archive.read(name)
                    if len(content) != entry['bytes'] or hashlib.sha256(content).hexdigest() != entry['sha256']:
                        fail('Release file checksum failed: ' + name)
            elif args.expected_sha256:
                fail('Verified deployments require a release manifest.')
            STAGE.mkdir()
            try:
                archive.extractall(str(STAGE))
                for item in STAGE.rglob('*'):
                    item.chmod(0o755 if item.is_dir() else 0o644)
                STAGE.chmod(0o755)
            except Exception:
                shutil.rmtree(str(STAGE))
                raise
    # Preserve the original site's files (including default.php) in a backup.
    timestamp = datetime.datetime.utcnow().strftime("%Y%m%d-%H%M%S")
    backup = ROOT / ("public_html.backup-" + timestamp)
    if backup.exists():
        fail("Backup path already exists; no changes made.")
    print("{} Backing up old web root...".format(PREFIX))
    TARGET.rename(backup)
    try:
        STAGE.rename(TARGET)
    except Exception:
        backup.rename(TARGET)
        raise
    print("{} SUCCESS. Site: {}".format(PREFIX, NEW_ORIGIN))
    print("{} Previous site safely backed up: {}".format(PREFIX, backup))
    print('{} Verified GitHub release: {}'.format(PREFIX, revision))
    if manifest:
        print('{} Source commit: {} ({} files verified)'.format(PREFIX, manifest['sourceCommit'], len(manifest['files'])))
    print("{} The host and CDN may need a cache refresh.".format(PREFIX))

if __name__ == "__main__":
    main()
