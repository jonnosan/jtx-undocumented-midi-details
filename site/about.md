# About the jamtronix wiki

Starting points for custom firmware on vintage synths, drum machines, samplers and effects. For each device the site
records its CPU and the tools that read and build code for it, where its program lives, how an update gets in, which
emulators run it, what can harm it or its data while you work, and what it does over MIDI beyond what its maker
documented: remote front panels, disk and memory commands, diagnostics, test modes and boot loaders. Most of it was
found by reading a device's firmware and trying the results on a real unit. It is here so that other owners, tool
writers and firmware authors don't have to repeat the work; [Starting a firmware project](/topics/starting-a-firmware-project/)
is the way in.

## Where it comes from

Every page is generated from the GitHub repository
**[jonnosan/jtx-undocumented-midi-details](https://github.com/jonnosan/jtx-undocumented-midi-details)**, where the
findings are kept as Markdown, one folder per device. Nothing is edited on the site itself: a change merged in the
repository appears here at the next build. To add a device, a finding or a correction, send a pull request or open an
issue there ([Contributing](/contributing/)).

Each device page is also served as Markdown (`/<device>/index.md`), with a JSON device index at
[/data/devices.json](/data/devices.json) and a summary for AI agents at [/llms.txt](/llms.txt).

## Privacy

Visits are counted with [Cloudflare Web Analytics](https://www.cloudflare.com/web-analytics/), to see which pages are
used and where readers come from. It sets no cookies and doesn't follow you to other sites. To count a visit, your
browser loads a small script from Cloudflare and tells it the page, the page you came from, and how fast it loaded;
like any request, that shows Cloudflare your IP address. A content blocker stops it, and nothing here depends on it.

The site is hosted on GitHub Pages, and [GitHub logs visitors' IP addresses](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages#data-collection)
for security. There are no accounts, forms or adverts here.

<!-- README: Provenance -->

<!-- README: What is never here -->

<!-- README: How this is made -->

<!-- README: Contributors -->

<!-- README: License -->
