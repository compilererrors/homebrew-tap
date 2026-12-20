class Lenovokeyb < Formula
  desc "Remap Lenovo Enhanced Performance USB Keyboard hotkeys on macOS"
  homepage "https://github.com/compilererrors/lenovo-enhanced-keyboard-mac-tools"
  url "https://github.com/compilererrors/lenovo-enhanced-keyboard-mac-tools/archive/4bac3ec2ac0ab603a7faeffb60b88bc3b1343eea.tar.gz"
  version "0.1.0"
  sha256 "080dba231a6d4e47d1a2cd65602fe47d5a837d0fc9700af31c6a5165f72a6dfd"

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
