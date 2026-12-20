class Lenovokeyb < Formula
  desc "Remap Lenovo Enhanced Performance USB Keyboard hotkeys on macOS"
  homepage "https://github.com/compilererrors/lenovo-enhanced-keyboard-mac-tools"
  url "https://github.com/compilererrors/lenovo-enhanced-keyboard-mac-tools/releases/download/v0.1.0/lenovokeyb-0.1.0.tar.gz"
  version "0.1.0"
  revision 1
  sha256 "4013a5637551a3c5cbe658a8eaed6dab8104b45f6cc646c9392ce9e0dcee25d3"

  depends_on :macos
  depends_on "python@3.14"

  def install
    libexec.install "lenovokeyb"
    python = Formula["python@3.14"].opt_bin/"python3.14"
    (bin/"lenovokeyb").write_env_script python, "-Ps -m lenovokeyb.cli", PYTHONPATH: libexec
  end

  test do
    assert_match "usage: lenovokeyb", shell_output("#{bin}/lenovokeyb --help")
  end
end
