"""Refresh pinned packages from stable, immutable GitHub releases."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
CASKS = {
    "MyMole": "MyMole-{version}-build{build}-macOS-arm64.zip",
    "Rune": "Rune-{version}-macOS-arm64.zip",
    "Storebench": "Storebench-{version}-macOS-universal.zip",
}
SOURCES = {"MacHue": "machue", "lenovo-enhanced-keyboard-mac-tools": "lenovokeyb"}
SHA = r"[0-9a-f]{64}"
VERSION = r"(?:0|[1-9]\d*)(?:\.(?:0|[1-9]\d*)){1,2}"


def latest(repo):
    endpoint = f"repos/compilererrors/{repo}/releases/latest"
    result = subprocess.run(["gh", "api", endpoint], capture_output=True, text=True)
    if result.returncode:
        if repo in SOURCES and "HTTP 404" in result.stderr:
            # Distinguish a project with no releases from a missing repository.
            subprocess.run(["gh", "api", "--silent", endpoint.removesuffix("/latest")], check=True)
            return None
        raise ValueError("could not read latest release")
    return json.loads(result.stdout)


def verify(url, expected, size):
    digest = hashlib.sha256()
    count = 0
    with urllib.request.urlopen(url, timeout=60) as response:
        if not response.url.startswith("https://"):
            raise ValueError("unexpected redirect")
        while chunk := response.read(1024 * 1024):
            count += len(chunk)
            if count > size:
                raise ValueError("oversized download")
            digest.update(chunk)
    if count != size or digest.hexdigest() != expected:
        raise ValueError("download does not match release digest")


def asset(release, repo, filename, download=True):
    matches = [a for a in release["assets"] if a["name"] == filename]
    if len(matches) != 1:
        raise ValueError(f"expected exactly one {filename}")
    item = matches[0]
    url = f'https://github.com/compilererrors/{repo}/releases/download/{release["tag_name"]}/{filename}'
    sha = re.fullmatch(f"sha256:({SHA})", item.get("digest") or "")
    if (item["state"] != "uploaded" or item["browser_download_url"] != url
            or not sha or not 0 < item["size"] <= 512 * 1024 * 1024):
        raise ValueError("invalid release asset metadata")
    if download:
        verify(url, sha[1], item["size"])
    return url, sha[1]


def replace(text, pattern, value):
    updated, count = re.subn(pattern, value, text, flags=re.MULTILINE)
    if count != 1:
        raise ValueError("unexpected package layout")
    return updated


def update(repo, text, release):
    if not release:
        return text
    cask = repo in CASKS
    if release["draft"] or release["prerelease"] or not release["published_at"]:
        raise ValueError("not a published stable release")
    tag = release["tag_name"]
    match = re.fullmatch(rf"v({VERSION})" + (r"-build([1-9]\d*)" if cask else ""), tag, re.ASCII)
    if not match:
        raise ValueError("unexpected release tag format")
    version = match[1]
    build = match[2] if cask else None
    target = f"{version},{build}" if cask else version
    current = re.search(r'^  version "([0-9.,]+)"$', text, re.MULTILINE)[1]
    snapshot = repo in SOURCES and "/archive/" in text

    def order(value):
        app, _, number = value.partition(",")
        parts = [int(x) for x in app.split(".")]
        return (*parts, *([0] * (3 - len(parts))), int(number or 0))

    if order(target) < order(current):
        raise ValueError("refusing a downgrade")
    change = target != current or snapshot
    if change and release.get("immutable") is not True:
        raise ValueError("new release is mutable")
    updated = replace(text, r'^  version "[0-9.,]+"$', f'  version "{target}"')
    if cask:
        filename = CASKS[repo].format(version=version, build=build)
        url, digest = asset(release, repo, filename, change)
        resolved = updated.replace("#{version.csv.first}", version).replace("#{version.csv.second}", build)
        if f'url "{url}"' not in resolved:
            raise ValueError("cask URL does not match release")
    elif repo in SOURCES:
        filename = f"{SOURCES[repo]}-{version}.tar.gz"
        url, digest = asset(release, repo, filename, change)
        updated = replace(updated, r'^  url "https://github\.com/[^"]+"$', f'  url "{url}"')
        if snapshot and target == current:
            updated = updated.replace(f'  version "{target}"', f'  version "{target}"\n  revision 1')
        elif target != current:
            updated = re.sub(r"^  revision \d+\n", "", updated, flags=re.MULTILINE)
    else:
        for arch in ("arm64", "x86_64"):
            url, digest = asset(release, repo, f"razecli-macos-{arch}", change)
            if f'url "{url}", using: :nounzip' not in updated.replace("#{version}", version):
                raise ValueError("binary URL does not match release")
            updated = replace(updated, rf'(razecli-macos-{arch}", using: :nounzip\n    sha256 "){SHA}"$', rf'\g<1>{digest}"')
    if repo != "RazeCLI":
        updated = replace(updated, rf'^  sha256 "{SHA}"$', f'  sha256 "{digest}"')
    if not change and updated != text:
        raise ValueError("existing version differs from the pinned package")
    return updated


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="apply verified changes")
    args = parser.parse_args()
    failed = False
    for repo in [*CASKS, "RazeCLI", *SOURCES]:
        name = SOURCES.get(repo, repo.lower())
        path = ROOT / ("Casks" if repo in CASKS else "Formula") / f"{name}.rb"
        try:
            original = path.read_text()
            updated = update(repo, original, latest(repo))
            if updated != original:
                subprocess.run(["ruby", "-c"], input=updated, text=True, check=True)
                if args.write:
                    path.write_text(updated)
                print(f"{name}: verified update")
            else:
                print(f"{name}: unchanged")
        except Exception as error:
            print(f"{name}: {error}", file=sys.stderr)
            failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
