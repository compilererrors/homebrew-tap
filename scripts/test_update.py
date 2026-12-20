import io
import unittest
from unittest.mock import patch
import update

ZERO = "0" * 64
ONE = "1" * 64


def release(repo, tag, files):
    return dict(tag_name=tag, immutable=True, published_at="2025-01-01", draft=False,
                prerelease=False, assets=[
                    dict(name=f, state="uploaded", digest="sha256:" + digest, size=1,
                         browser_download_url=f"https://github.com/compilererrors/{repo}/releases/download/{tag}/{f}")
                    for f, digest in files.items()])


def package(filename):
    return (update.ROOT / filename).read_text()


class UpdateTests(unittest.TestCase):
    def setUp(self):
        self.text = package("Casks/mymole.rb")
        self.rel = release("MyMole", "v99.1-build777", {"MyMole-99.1-build777-macOS-arm64.zip": ONE})

    @patch("update.verify")
    def test_build(self, verify):
        text = update.update("MyMole", self.text, self.rel)
        self.assertIn('version "99.1,777"', text)
        self.assertIn(ONE, text)
        self.assertEqual(update.update("MyMole", text, self.rel), text)
        verify.assert_called_once()

    def test_reject_unsafe_metadata(self):
        for field, value in [("tag_name", "v7.1-build42/other"), ("tag_name", "v0.1-build1"),
                             ("draft", True), ("prerelease", True), ("immutable", False),
                             ("assets", []), ("assets", self.rel["assets"] * 2)]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                update.update("MyMole", self.text, dict(self.rel, **{field: value}))
        for field, value in [("digest", ""), ("browser_download_url", "https://example.invalid/")]:
            with self.assertRaises(ValueError):
                update.update("MyMole", self.text, dict(self.rel, assets=[dict(self.rel["assets"][0], **{field: value})]))

    @patch("update.verify")
    def test_both_binaries(self, verify):
        rel = release("RazeCLI", "v99.1.0", {"razecli-macos-arm64": ZERO, "razecli-macos-x86_64": ONE})
        text = update.update("RazeCLI", package("Formula/razecli.rb"), rel)
        self.assertLess(text.index(ZERO), text.index(ONE))
        self.assertEqual(verify.call_count, 2)
        rel["assets"][1]["digest"] = "sha256:" + ZERO
        with self.assertRaises(ValueError):
            update.update("RazeCLI", text, rel)

    @patch("update.verify")
    def test_first_tag_upgrades_snapshot(self, verify):
        source = f'  url "https://github.com/example/project/archive/example.tar.gz"\n  version "0.1.0"\n  sha256 "{ZERO}"\n'
        first = release("MacHue", "v0.1.0", {"machue-0.1.0.tar.gz": ONE})
        second = release("MacHue", "v0.1.1", {"machue-0.1.1.tar.gz": ZERO})
        text = update.update("MacHue", source, first)
        self.assertIn("revision 1", text)
        self.assertEqual(update.update("MacHue", text, first), text)
        self.assertNotIn("revision", update.update("MacHue", text, second))

    @patch("update.subprocess.check_output")
    def test_only_requested_release(self, query):
        import json
        tag = self.rel["tag_name"]
        query.return_value = json.dumps(self.rel)
        self.assertEqual(update.published("MyMole", tag), self.rel)
        query.assert_called_once()
        self.assertTrue(query.call_args.args[0][-1].endswith(f"/MyMole/releases/tags/{tag}"))
        with self.assertRaises(ValueError):
            update.published("MyMole", "v99.1-build778")

    @patch("update.subprocess.check_output")
    def test_bad_tag_does_not_send_a_request(self, query):
        for tag in ("", "main", "v1.0", "v1.0-build2?other"):
            with self.assertRaises(ValueError):
                update.published("Rune", tag)
        query.assert_not_called()

    def test_bad_download(self):
        response = io.BytesIO(b"x")
        response.url = "https://example.invalid/asset"
        with patch("urllib.request.urlopen", return_value=response), self.assertRaises(ValueError):
            update.verify(response.url, ZERO, 1)


if __name__ == "__main__":
    unittest.main()
