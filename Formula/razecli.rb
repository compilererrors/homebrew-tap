class Razecli < Formula
  desc "Configure Razer mice from the terminal"
  homepage "https://github.com/compilererrors/RazeCLI"
  version "0.3.2"

  on_arm do
    url "https://github.com/compilererrors/RazeCLI/releases/download/v#{version}/razecli-macos-arm64", using: :nounzip
    sha256 "b07fc5e25d23ad1337d365cf12a0c4f62d3222e88ff15697d760bd9ef1a5f402"
  end
  on_intel do
    url "https://github.com/compilererrors/RazeCLI/releases/download/v#{version}/razecli-macos-x86_64", using: :nounzip
    sha256 "413dd9973c5967086e0b1c163eae775d6034724842ec8569a1ba259196a5ddfb"
  end

  depends_on :macos

  def install
    bin.install Dir["razecli-macos-*"].fetch(0) => "razecli"
    chmod 0755, bin/"razecli"
  end

  test do
    assert_match "usage: razecli", shell_output("#{bin}/razecli --help")
  end
end
