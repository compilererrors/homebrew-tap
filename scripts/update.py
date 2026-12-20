"""Refresh pinned packages from stable, immutable GitHub releases."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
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


def published(repo, tag):
    pattern = rf"v{VERSION}" + (r"-build[1-9]\d*" if repo in CASKS else "")
    if not re.fullmatch(pattern, tag, re.ASCII):
        raise ValueError("unexpected release tag format")
    endpoint = f"repos/compilererrors/{repo}/releases/tags/{tag}"
    release = json.loads(subprocess.check_output(["gh", "api", endpoint], text=True))
    if release["tag_name"] != tag:
        raise ValueError("release does not match the requested tag")
    return release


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
    if release.get("immutable") is not True:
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


def refresh(repo, tag, root, write):
    name = SOURCES.get(repo, repo.lower())
    path = root / ("Casks" if repo in CASKS else "Formula") / f"{name}.rb"
    if path.is_symlink() or not path.is_file() or path.resolve().parent.parent != root.resolve():
        raise ValueError("unexpected package path")
    original = path.read_text()
    updated = update(repo, original, published(repo, tag))
    if updated == original:
        print(f"{name} already matches {tag}")
        return
    subprocess.run(["ruby", "-c"], input=updated, text=True, check=True)
    if write:
        path.write_text(updated)
    print(f"{name} verified at {tag}")
    return path.relative_to(root).as_posix()


def publish(repo, tag):
    """Update a clean copy of main using the local admin's GitHub CLI session."""
    if os.environ.get("GITHUB_ACTIONS"):
        raise SystemExit("Publish from the release machine.")
    remote = "https://github.com/compilererrors/homebrew-tap.git"
    message = "Update verified Homebrew release"
    owner = subprocess.check_output(
        ["gh", "api", "repos/compilererrors/homebrew-tap", "--jq", ".permissions.admin"], text=True
    ).strip()
    if owner != "true":
        raise SystemExit("Repository admin access required.")

    with tempfile.TemporaryDirectory() as folder:
        def git(*args):
            return subprocess.check_output(["git", *args], cwd=folder, text=True).rstrip("\n")

        def check_patch(*args):
            patch = git("diff", "--no-ext-diff", "--no-textconv", "--unified=0", *args)
            subprocess.run([sys.executable, "-I", "-B", ROOT / "scripts/check_diff.py"],
                           input=patch, text=True, check=True)

        git("clone", "--quiet", "--depth=1", "--no-tags", "--branch", "main", remote, ".")
        parent = git("rev-parse", "HEAD")
        package = refresh(repo, tag, Path(folder), True)
        if package is None:
            return
        if git("diff", "--name-only") != package or git("diff", "--cached", "--name-only"):
            raise SystemExit("Expected only the requested package.")
        git("diff", "--check")
        check_patch()
        verified = (Path(folder) / package).read_text()
        git("add", "--", package)
        check_patch("--cached")
        expected = f'{git("config", "user.name")} <{git("config", "user.email")}>'
        for role in ("AUTHOR", "COMMITTER"):
            if git("var", f"GIT_{role}_IDENT").rsplit(" ", 2)[0] != expected:
                raise SystemExit("Check the configured Git identity.")
        if (git("diff", "--cached", "--name-only") != package
                or git("show", ":" + package) != verified.rstrip("\n")):
            raise SystemExit("Unexpected staged files.")
        git("commit", "-q", "-m", message)
        head = git("rev-parse", "HEAD")
        if (git("log", "-1", "--format=%P%n%an <%ae>%n%cn <%ce>%n%B", head)
                != "\n".join([parent, expected, expected, message])
                or git("diff", "--name-only", parent, head) != package
                or git("show", f"{head}:{package}") != verified.rstrip("\n")
                or git("remote", "get-url", "--push", "origin") != remote):
            raise SystemExit("Review the outgoing commit.")
        check_patch(parent, head)
        git("-c", "credential.helper=", "-c", "credential.helper=!gh auth git-credential",
            "push", "origin", f"{head}:refs/heads/main")
        print(f"Published {package} for {tag}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True, choices=[*CASKS, "RazeCLI", *SOURCES])
    parser.add_argument("--tag", required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="apply the verified update locally")
    mode.add_argument("--publish", action="store_true", help="publish the verified update as repo admin")
    args = parser.parse_args()
    if args.publish:
        publish(args.project, args.tag)
    else:
        refresh(args.project, args.tag, ROOT, args.write)


if __name__ == "__main__":
    main()
