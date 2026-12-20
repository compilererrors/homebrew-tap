class Machue < Formula
  desc "Control Philips Hue lights from the terminal"
  homepage "https://github.com/compilererrors/MacHue"
  url "https://github.com/compilererrors/MacHue/releases/download/v0.1.0/machue-0.1.0.tar.gz"
  version "0.1.0"
  revision 1
  sha256 "da6549fdaa5a65c359bb9fda1d4548df388f82537267c38ceeb88be294c432f4"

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
