class Machue < Formula
  desc "Control Philips Hue lights from the terminal"
  homepage "https://github.com/compilererrors/MacHue"
  url "https://github.com/compilererrors/MacHue/archive/1d173c4c6b7a9ebc5f1fa9b52326fc376145f50c.tar.gz"
  version "0.1.0"
  sha256 "c04cd9652099f63ccff16b3ec4db77844963bf4723506b1819e67e26962a93a8"

  depends_on "python@3.14"

  def install
    libexec.install "machue"
    python = Formula["python@3.14"].opt_bin/"python3.14"
    (bin/"machue").write_env_script python, "-Ps -m machue.cli", PYTHONPATH: libexec
    (bin/"machue-tui").write_env_script python, "-Ps -m machue.tui", PYTHONPATH: libexec
  end

  test do
    assert_match "MacHue CLI", shell_output("#{bin}/machue --help")
    assert_match "MacHue TUI", shell_output("#{bin}/machue-tui --help")
  end
end
