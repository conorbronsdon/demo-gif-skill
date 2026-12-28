<div align="center">

# demo-gif

> **Maintenance mode.** This project is stable and receives security fixes. New features aren't planned, but issues and pull requests are still welcome.

Add a demo GIF to any repo's README in one prompt. Scripted, reproducible recordings — vhs for terminals, Playwright for web apps — rendered, optimized, and embedded.

[![GitHub stars](https://img.shields.io/github/stars/conorbronsdon/demo-gif-skill?style=social)](https://github.com/conorbronsdon/demo-gif-skill/stargazers)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg?style=flat-square)](LICENSE)
[![X](https://img.shields.io/badge/X-@ConorBronsdon-black?style=flat-square&logo=x)](https://x.com/ConorBronsdon)

<img src="docs/demo.gif" width="800" alt="Terminal session catting docs/sample.tape, a minimal vhs recording script, then running ls -la on the rendered docs/sample.gif to show its real file size (3890 bytes)" />

</div>

---

A skill for [Claude Code](https://docs.anthropic.com/en/docs/claude-code) and any [agentskills.io](https://agentskills.io)-compatible agent. Point it at a CLI tool, a TUI, a web app, or a library and it picks a recording method, generates a reproducible recording script, renders it, shrinks the file, and drops in the right markdown — turning "add a demo gif to this README" into a one-prompt task instead of a 45-minute detour into screen recording software, hand-tuned ffmpeg flags, and a 30 MB file nobody wants to commit.

The GIF above is the skill dogfooding itself: `docs/demo.tape` and `docs/sample.tape` are both committed, so it's regenerable exactly the way Step 5 recommends. See the tape files for two real findings from building it — `vhs` isn't on PATH inside vhs's own recorded shell, and nesting a live `vhs` render inside another vhs recording crashes go-rod.

## What it does

1. Looks at the repo and figures out what kind of demo fits: terminal recording for a CLI or TUI, browser recording for a web app, a REPL/example script for a library.
2. Writes a recording script instead of eyeballing a screen capture. Terminal demos use [vhs](https://github.com/charmbracelet/vhs) `.tape` files, which are plain text and re-runnable, so the demo can be regenerated later when the tool changes. Web demos use a Playwright script.
3. Renders it, then optimizes: frame rate, width, and lossy compression tuned to land under 8 MB.
4. Embeds it in the README with real alt text, committed to the repo instead of pointed at an external image host.

## Install

Clone the repo, then copy it into your project's skills directory:

```bash
git clone https://github.com/conorbronsdon/demo-gif-skill
mkdir -p /path/to/your-project/.claude/skills
cp -r demo-gif-skill /path/to/your-project/.claude/skills/demo-gif
```

Use `~/.claude/skills/demo-gif` instead for a global install. Copy the whole folder, not just `SKILL.md`: the skill reads `references/` and `examples/` from beside it.

This repo has no Claude Code plugin manifest, so `claude plugin marketplace add` does not work with it. For Codex, see [Codex plugin packaging](#codex-plugin-packaging).

Once it's in place, Claude Code will pick it up automatically when a prompt matches (see below). No extra configuration needed.

## Usage

Drop it into a Claude Code session in the target repo and ask for what you want:

- "Add a demo gif to this README"
- "Record a demo of the CLI and put it at the top of the README"
- "This repo needs a demo showing the login flow"

Claude Code reads `SKILL.md`, works out whether the repo is a CLI, TUI, web app, or library, and walks the recording → render → optimize → embed pipeline. It'll ask if it's genuinely unsure what to demo (which screen, which flow), but otherwise it should get to a working GIF without much back and forth.

## Requirements

You need at least one of these installed, depending on what you're demoing:

- **Terminal demos:** [vhs](https://github.com/charmbracelet/vhs) (`brew install vhs`, `scoop install vhs`, `go install github.com/charmbracelet/vhs@latest`, or Docker). vhs itself shells out to `ttyd` and `ffmpeg`, so those need to be on PATH too (scoop's manifest installs both as dependencies automatically). No vhs available? Fall back to [asciinema](https://asciinema.org/) + [agg](https://github.com/asciinema/agg) — covered in `references/tape-cookbook.md`.
- **Web app demos:** [Playwright](https://playwright.dev/) plus a browser for it (`npm install -D @playwright/test tsx`, then `npx playwright install chromium`; `tsx` runs `examples/web-demo.spec.ts`), and [ffmpeg](https://ffmpeg.org/) for the video-to-GIF conversion.
- **Optimization:** [gifsicle](https://www.lcdf.org/gifsicle/) for the final size pass. Optional: [gifski](https://gif.ski/) as an alternative GIF encoder for image-heavy content.

None of these are bundled. The skill tells you what's missing and how to install it if a command fails.

## Verify an existing demo

Run this from the repository root. Pass the actual GIF and README paths.

```sh
python3 scripts/check_demo.py docs/demo.gif --readme README.md --decode
```

The Python 3 checker reports dimensions, bytes, frame count, encoded duration
and the loop extension (zero requests infinite looping). Use `--decode` for a
full FFmpeg decode and a comparison between decoded and declared frame counts.
Without it, the script checks container structure only.
The optional README check recognizes relative HTML images and Markdown
images with inline paths or single-line reference definitions. For example,
`![Run the CLI][demo]` can point to `[demo]: <docs/demo file.gif>`. Every
matching image needs nonempty alt text. Review multiline Markdown, nested
image descriptions and generated markup manually.

Exit 0 means the requested checks passed. Exit 1 flags a failed check, including
a single frame or a file of 8,000,000 bytes or more. Exit 2 means invalid input
or an unavailable check. Duration and loop suggestions are advisory. Always
review playback at display width and check the description against the demo.

## What's in here

```
demo-gif-skill/
├── SKILL.md                    # the skill itself — core flow and decision logic
├── .codex-plugin/
│   └── plugin.json             # Codex plugin manifest (see "Codex plugin packaging")
├── skills/
│   └── demo-gif/SKILL.md       # plugin discovery adapter; defers to the root SKILL.md
├── scripts/check_demo.py       # container, README and optional decode checks
├── references/
│   ├── tape-cookbook.md        # full vhs .tape command reference + patterns
│   └── web-capture.md          # Playwright recording + ffmpeg GIF conversion recipes
├── examples/
│   ├── cli-demo.tape           # complete, adaptable vhs example
│   └── web-demo.spec.ts        # complete, adaptable Playwright example
├── docs/
│   ├── demo.tape                # records this README's own demo.gif
│   ├── demo.gif                 # embedded above — the skill dogfooding itself
│   ├── sample.tape              # tiny sample tape — demo.tape cats it and checks its size
│   ├── sample.gif               # pre-rendered output of sample.tape
│   ├── social-preview-assets/   # image used by the card source
│   ├── social-preview.html      # source of the GitHub social preview image
│   └── social-preview.png       # GitHub social preview image
├── LICENSE
├── README.md
└── SECURITY.md
```

`SKILL.md` is what Claude Code actually loads and follows. The `references/` files are pulled in as needed for the deeper command syntax so the main skill file stays short. `examples/` are working starting points, not templates to fill in blanks on — copy one, adapt the parts specific to your tool.

## Notes on the approach

Screen-recording software gets you a GIF once. A `.tape` file or a Playwright script gets you a GIF you can regenerate every time the tool's output changes, which is the actual problem with demo GIFs going stale in READMEs. That reproducibility is the whole reason this skill defaults to vhs and Playwright instead of "record your screen and trim it in an editor."

The size targets and flag choices in `SKILL.md` and the reference docs were checked against the tools' actual documentation (and, where the tool was available locally, against real `--help` output) rather than assumed. If a flag has since changed in a newer release, `vhs validate`, `ffmpeg -h filter=<name>`, and `gifsicle --help` are the fastest way to confirm current behavior.

## Codex plugin packaging

The repository root is also a Codex plugin: its manifest is
[`.codex-plugin/plugin.json`](.codex-plugin/plugin.json), and `skills/`
contains the discovery adapter. Keep the whole repository when installing the
plugin; the adapter reads the canonical root `SKILL.md` and its bundled
resources. Existing standalone skill installations still work.

Run the skill against your target repository, not the plugin installation
directory. Plugin installation does not install external tools or authorize
changes to your files.

## More from me

- [avoid-ai-writing](https://github.com/conorbronsdon/avoid-ai-writing): a skill that audits and rewrites text to remove AI writing patterns.
- [What I'm building](https://conorbronsdon.com/builds/?utm_source=github&utm_medium=referral&utm_campaign=repo-readme&utm_content=demo-gif-skill): agent skills, MCP servers and creator tools.
- [Chain of Thought](https://chainofthought.show/?utm_source=github&utm_medium=referral&utm_campaign=repo-readme&utm_content=demo-gif-skill): conversations with the people shipping AI systems.

## License

MIT. See `LICENSE`.

## About

Built by [Conor Bronsdon](https://conorbronsdon.com/?utm_source=github&utm_medium=referral&utm_campaign=repo-readme&utm_content=demo-gif-skill) — host of [Chain of Thought](https://chainofthought.show/?utm_source=github&utm_medium=referral&utm_campaign=repo-readme&utm_content=demo-gif-skill), a podcast on AI engineering. More skills and tools at [github.com/conorbronsdon](https://github.com/conorbronsdon) · [X](https://x.com/ConorBronsdon) · [LinkedIn](https://www.linkedin.com/in/conorbronsdon/).

## Disclaimer

_This is an independent personal project, not affiliated with, sponsored by, or endorsed by any company. All views expressed are my own._
