cask "storebench" do
  version "1.0,67"
  sha256 "d0e3e39136464d16b854318a940dea9a167cf93ded61996c25aa9595820e8d26"

  url "https://github.com/compilererrors/Storebench/releases/download/v#{version.csv.first}-build#{version.csv.second}/Storebench-#{version.csv.first}-macOS-universal.zip"
  name "Storebench"
  desc "Manage App Store Connect listings, prices, and releases"
  homepage "https://github.com/compilererrors/Storebench"

  depends_on macos: :sonoma

  app "Storebench.app"
end
