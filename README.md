# Homebrew packages for Mac

Run the command for the app you want in Terminal with [Homebrew](https://brew.sh/) installed. Homebrew adds this tap automatically. If it asks whether to trust a package, check its name and source before confirming.

## MyMole

[MyMole](https://github.com/compilererrors/MyMole) maps disk usage and helps you clean up files. The GitHub edition requires Apple silicon and macOS 26 or later.

```sh
brew install --cask compilererrors/tap/mymole
```

## Rune

[Rune](https://github.com/compilererrors/Rune) is a Kubernetes client. The GitHub edition supports external credential helpers and requires Apple silicon and macOS 14 or later.

```sh
brew install --cask compilererrors/tap/rune
```

## Storebench

[Storebench](https://github.com/compilererrors/Storebench) manages App Store Connect listings, prices and releases. It runs on Apple silicon and Intel Macs with macOS 14 or later.

```sh
brew install --cask compilererrors/tap/storebench
```

## RazeCLI

[RazeCLI](https://github.com/compilererrors/RazeCLI) configures Razer mice. Homebrew selects the standalone binary for Apple silicon or Intel.

```sh
brew install compilererrors/tap/razecli
```

Run `razecli --help` to see the available commands.

## MacHue

[MacHue](https://github.com/compilererrors/MacHue) controls Philips Hue lights through a local bridge.

```sh
brew install compilererrors/tap/machue
```

Use `machue --help` for setup or `machue-tui` for the interactive interface.

## Lenovo keyboard tools

[lenovokeyb](https://github.com/compilererrors/lenovo-enhanced-keyboard-mac-tools) remaps hotkeys on the Lenovo Enhanced Performance USB Keyboard.

```sh
brew install compilererrors/tap/lenovokeyb
```

Run `lenovokeyb --help` to review the available commands.

## Updates

Run `brew update` to refresh package definitions. Use `brew upgrade --cask compilererrors/tap/mymole` for a Mac app or `brew upgrade compilererrors/tap/machue` for a command-line tool, replacing the name with the package you installed.

Homebrew verifies the SHA-256 checksum of each download.

## How package updates work

A release publisher starts **Update Homebrew packages** for one project and one tag after publishing. The workflow accepts only stable, immutable releases. It verifies the asset size and SHA-256 digest before updating the selected package. Repeating the same request creates no commit.

To retry a failed update or handle a release published outside the release tools, select the project and its exact tag in the Actions tab. For example, to retry a Rune release using GitHub CLI, substitute its tag in the following command.

```sh
gh workflow run update.yml --repo compilererrors/homebrew-tap --ref main -f project=Rune -f tag=v1.2-build34
```

Mac apps use tags such as `v1.2-build34` with a ZIP matching the cask URL. RazeCLI uses a tag such as `v1.2.3` with both standalone macOS binaries. MacHue and lenovokeyb use the same tag format with a source package named `machue-1.2.3.tar.gz` or `lenovokeyb-1.2.3.tar.gz`.

Run `python3 -B scripts/test_update.py` for offline tests or `python3 -B scripts/update.py --project Rune --tag v1.2-build34` with a published tag to check GitHub without writing files. The live check requires GitHub CLI, Python 3.10 or later and Ruby.
