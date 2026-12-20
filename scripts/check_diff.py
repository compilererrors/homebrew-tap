"""Allow only version, checksum and source archive changes in a tap update."""

import re
import sys

package = re.compile(r"(?:Casks/(?:rune|storebench|mymole)|Formula/(?:razecli|machue|lenovokeyb))\.rb")
value = re.compile(
    r'  version "[0-9.,]+"|  revision 1|  (?:  )?sha256 "[0-9a-f]{64}"|'
    r'  url "https://github\.com/(?:compilererrors/(?:MacHue|lenovo-enhanced-keyboard-mac-tools)/'
    r'(?:archive/[0-9a-f]{40}|releases/download/v[0-9.]+/(?:machue|lenovokeyb)-[0-9.]+))\.tar\.gz"'
)
changes = 0
for line in sys.stdin.read().splitlines():
    if line.startswith("diff --git "):
        _, _, left, right = line.split()
        if not package.fullmatch(left[2:]) or left[2:] != right[2:]:
            sys.exit("Unexpected file")
    elif line.startswith(("index ", "@@ ", "--- a/", "+++ b/")):
        continue
    elif line.startswith(("+", "-")) and value.fullmatch(line[1:]):
        changes += 1
    else:
        sys.exit("Unexpected package change")
if not changes:
    sys.exit("Expected a package change")
