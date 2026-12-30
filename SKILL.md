---
name: demo-gif
description: Record, render, optimize, and embed a demo GIF in a repo's README. Use when asked to add a demo gif, record a demo, refresh or re-record an outdated demo, show the tool in action, or make a README more visual.
license: MIT
compatibility: Any AI coding assistant that supports agentskills.io SKILL.md format (Claude Code, Cursor, OpenClaw, Hermes Agent, etc.). Requires vhs or Playwright plus ffmpeg on the host for rendering.
metadata:
  version: "1.1.0"
  author: Conor Bronsdon
  tags: demo gif readme recording vhs playwright documentation
  agentskills_spec: "1.0"
---

# demo-gif

Turns "add a demo GIF to this README" into a repeatable pipeline: pick the right recording method for the project, generate a reproducible recording script, render it, optimize the file size, and embed it in the README correctly.

Don't screen-record by hand and drop a 40 MB file in the repo. Every step here is scripted so the demo can be regenerated later when the tool changes.

## Step 1 — Detect what kind of demo fits

First check whether the repo already has a demo: a GIF in the README, a `.tape` file, or a recording script. If a script exists, update and re-render it instead of writing a new one, and keep the GIF's path so existing embeds still work.

Otherwise, look at the repo before picking a method.

| Signal | Demo type | Method |
|---|---|---|
| `bin/`, a CLI entry point, `package.json` with a `bin` field, argparse/click/cobra code, a Dockerfile that runs a command | CLI tool | Terminal recording (vhs) |
| A TUI framework (bubbletea, ratatui, textual, blessed, ink) | TUI | Terminal recording (vhs), larger window |
| `package.json` with a frontend framework, a dev server script, `index.html` | Web app | Browser recording (Playwright + ffmpeg) |
| A library/SDK with no standalone entry point — README shows import + usage snippets | Library | REPL or a short example script, recorded as a terminal session |

If it's ambiguous, ask which surface the demo should show (the CLI, a specific screen, a code example) rather than guessing.

## Step 2 — Generate the recording script

**Terminal (CLI, TUI, library REPL) — preferred path: vhs**

[VHS](https://github.com/charmbracelet/vhs) by Charm renders a `.tape` file (a plain-text script of terminal actions) into a GIF/MP4/WebM. Anyone can re-run the script, which is why it's the default here over screen-recording software. The same tape can still look different on another machine if its font is missing there, so check every render.

Install:
- macOS: `brew install vhs`
- Windows: `scoop install vhs` (pulls in `ttyd` and `ffmpeg` as dependencies automatically) or `winget install charmbracelet.vhs`
- Linux (Debian/Ubuntu): vhs isn't in the default apt repos — add charm's repo first, then install: `curl -fsSL https://repo.charm.sh/apt/gpg.key | sudo gpg --dearmor -o /etc/apt/keyrings/charm.gpg && echo "deb [signed-by=/etc/apt/keyrings/charm.gpg] https://repo.charm.sh/apt/ * *" | sudo tee /etc/apt/sources.list.d/charm.list && sudo apt update && sudo apt install vhs ffmpeg`. Install `ttyd` separately from its [GitHub releases](https://github.com/tsl0922/ttyd/releases) — apt doesn't carry it.
- Any platform with Go: `go install github.com/charmbracelet/vhs@latest`
- Docker: `docker run --rm -v $PWD:/vhs ghcr.io/charmbracelet/vhs <file>.tape`

Write a `.tape` file. Minimum viable structure:

```tape
Output demo.gif

Set Shell "bash"
Set FontSize 18
Set Width 1200
Set Height 600
Set Theme "Dracula"

Type "your-cli --help"
Enter
Wait
Sleep 2s
```

Three rules prevent most bad renders:

- **`Wait` for output, then `Sleep` to let people read it.** Bare `Wait` pauses until the prompt returns. A `Sleep` guessed from how long a command took once will cut off a slower run. `Wait` also fails the render when it times out, which `Sleep` never does.
- **Put every `Set` line first**, straight after `Output` and `Require`. A `Set` after any other command, including `Env`, is ignored with only a warning.
- **Leave `FontFamily` unset** unless you need a specific font. A missing font falls back to badly spaced serif text without an error. If you do set it, end the list with `monospace`: `Set FontFamily "Fira Code, monospace"`.

See `references/tape-cookbook.md` for the full command reference, `Wait` patterns, typing-cadence guidance, and patterns for hiding setup steps. `examples/cli-demo.tape` is a complete runnable example.

Render with:
```
vhs demo.tape
```

**Terminal fallback — no vhs available**

If vhs can't be installed (locked-down CI box, unsupported OS), record with [asciinema](https://asciinema.org/) and convert with [agg](https://github.com/asciinema/agg):

```
asciinema rec demo.cast
agg demo.cast demo.gif --theme monokai --speed 1.5 --idle-time-limit 2
```

`asciinema rec` captures a live session (less reproducible than a `.tape` script — there's no re-runnable source of truth), so prefer vhs whenever it's available. Full flag notes in `references/tape-cookbook.md`.

**Web app — Playwright + ffmpeg**

Playwright can record a real browser session. Write a short script that opens the app, waits until it's ready, and only then starts recording:

```ts
const size = { width: 960, height: 600 };
const page = await browser.newPage({ viewport: size });
await page.goto('http://localhost:3000');
await page.getByRole('button', { name: 'Get Started' }).waitFor();

await page.screencast.start({ path: 'recordings/demo.webm', size });
await page.screencast.showActions({ cursor: 'pointer', style: { title: 'display: none' } });
// ...drive the demo interaction...
await page.screencast.stop();
```

- **Start recording after the page is ready.** Otherwise the GIF opens on a blank white page, which is also the first thing a README visitor sees.
- **Show the pointer.** Playwright recordings have no mouse cursor by default, so clicks look like the page changing by itself. `showActions` draws one.
- **Hide the action captions** with `title: 'display: none'`. They print raw selectors and any text you type, passwords included.
- **Type with `pressSequentially`**, not `fill`, which makes the text appear all at once.

This needs Playwright 1.64 or newer. See `references/web-capture.md` for the details and the `recordVideo` fallback for older versions, and `examples/web-demo.ts` for a complete script. Convert the resulting `.webm`/`.mp4` to GIF with the ffmpeg two-pass palette flow in Step 4 — don't skip straight to a naive single-pass GIF encode, it produces banding on anything but flat-color UI.

## Step 3 — Render

Before rendering check the selected route's executables with `command -v`, including ttyd for VHS and any binaries named in Require. Confirm each showcased command still exists in current help. Record the source revision and expected visible outcome. If a prerequisite is missing, identify it before attempting a render.

- Terminal: `vhs demo.tape` produces the GIF (or MP4/WebM — set the extension in the `Output` line) directly.
- Web: run the Playwright script, then convert video to GIF (Step 4 covers the conversion, which doubles as the optimization pass).

A clean exit doesn't mean a good recording. vhs exits 0 even when a recorded command prints `command not found`. You can't watch a GIF play, so turn it into a contact sheet, one frame per second, and open the image:

```bash
ffmpeg -v error -y -i demo.gif -vf "fps=1,scale=640:-1,tile=4x7" -frames:v 1 /tmp/demo-sheet.png
```

Use a higher `fps` or a bigger `tile` for fast or long recordings; 4x7 holds 28 frames, and extra frames are dropped. For a terminal demo, also add `Output "/tmp/demo.txt"` to the tape (absolute paths need the quotes). vhs writes the terminal text there, so you can search it for errors, private paths, usernames and tokens.

Re-record if:
- text is too small to read at the target embed width (see Step 5)
- the recording runs long — trim the script, don't just cut the GIF after the fact
- there's a visible mistake, a stray error, or dead time at the start/end
- it shows a home directory, username, token, or private hostname

## Step 4 — Optimize

Target: **under 8 MB** so it loads fast in a rendered README. GitHub also limits images and GIFs attached through its web editor to 10 MB. Most terminal demos should land well under 1 MB.

**From a video source (Playwright output) — ffmpeg two-pass palette:**

```bash
ffmpeg -i input.mp4 -vf "fps=12,scale=800:-1:flags=lanczos,palettegen=max_colors=128" palette.png

ffmpeg -i input.mp4 -i palette.png -lavfi "fps=12,scale=800:-1:flags=lanczos [x]; [x][1:v] paletteuse=dither=sierra2_4a" output.gif
```

Two-pass beats a single-pass `-vf ... format=gif` encode because `palettegen` builds a palette tuned to the actual frames instead of using a fixed 256-color web-safe table — noticeably fewer banding artifacts on UI screenshots. Both filters and their options (`max_colors`, `dither` mode, etc.) come straight from `ffmpeg -h filter=palettegen` / `filter=paletteuse` — run those locally to confirm on your ffmpeg build if flags don't match.

If [gifski](https://gif.ski/) is installed, it's a solid alternative for image-heavy web content: `gifski -o output.gif --fps 12 --width 800 frame*.png` (needs an image sequence, not a video file directly).

**Already a GIF (vhs output, or after the ffmpeg pass above) — gifsicle:**

```bash
gifsicle -O3 --lossy=30 --colors 128 output.gif -o output-optimized.gif
```

- `-O3` runs gifsicle's most aggressive frame-diffing optimization (slower, smaller output than `-O1`/`-O2`).
- `--lossy=N` trades fidelity for size; default lossiness is 20, `30`-`50` is usually still clean for terminal/UI captures. Push higher only if size is still over budget.
- `--colors 128` caps the palette; drop to `64` for terminal recordings (few colors anyway) if still over budget.

**Frame rate and dimensions** (apply at the `fps=`/`scale=` step above, or `Set Width` in vhs). `Set Framerate` changed nothing in vhs 0.12.2 with ffmpeg 6.1: GIFs came out at 25 fps whether it was 10 or 50. To lower a vhs GIF's frame rate, use the ffmpeg pass above with the GIF as input.
- 10-15 fps is enough for a UI/terminal demo and cuts file size hard vs. 30 fps — motion isn't the point, showing the flow is.
- ~800px wide reads fine at README scale; render wider only if code/text needs to stay legible.
- 10-25 seconds total. Longer demos should be several short GIFs (one per feature) rather than one long one. Loop-friendly: end on a state that flows back into the start, so the loop doesn't jump.

**Verify the result:**
```bash
ls -la output-optimized.gif   # confirm it's under 8 MB
```
If it's still too big: drop fps first, then width, then push `--lossy` higher, then cut duration. In that order — cutting duration first loses the most information for the least size gain.

Before embedding, decode the final animation with `ffmpeg -v error -xerror -i output-optimized.gif -f null -` using the actual chosen filename. Make a new contact sheet from the final file, since lossy compression can blur text. Look at the last frame at README display width too (`ffmpeg -v error -y -i output-optimized.gif -vf scale=800:-1 -update 1 /tmp/last.png`). Check clipping, unreadable text, blank frames, unintended private details and enough time to read the result. Compare the final visible output to the current command. Record any checks unavailable. Reject a smaller file that loses the demonstrated result.

## Step 5 — Embed in the README

- Put the file at `docs/demo.gif` or `.github/demo.gif` — commit it to the repo, don't point at an external host (imgur, a CDN, a gist). External hosts rot: links break, hotlinking gets blocked, and there's no guarantee the asset still matches the code it's demonstrating.
- Plain markdown for a straightforward embed:
  ```markdown
  ![Demo of tool-name showing X](docs/demo.gif)
  ```
  Write real alt text — what the GIF shows, not just "demo".
- Use an `<img>` tag instead when you need to control display width (GitHub renders markdown images at native size, which is often too wide):
  ```html
  <img src="docs/demo.gif" width="800" alt="Demo of tool-name showing X" />
  ```
- Prefer a single recording that remains readable on light and dark backgrounds. If you need separate variants, use the `<picture>` element, which GitHub documents for this, and check both files and the rendered README in each theme:
  ```html
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/demo-dark.gif">
    <source media="(prefers-color-scheme: light)" srcset="docs/demo-light.gif">
    <img src="docs/demo-light.gif" width="800" alt="Demo of tool-name showing X">
  </picture>
  ```
- Commit the `.tape` file or recording script next to the GIF, with the render command in a comment at the top. Without it, nobody can regenerate the demo.
- Placement: near the top of the README, right after the title/one-line description and before installation instructions. That's the point where a reader decides whether to keep reading.
- **Size sanity check before committing:** re-run `ls -la` on the final file and confirm it's under the 8 MB target from Step 4. Also check it renders — GitHub's README preview (or a local markdown preview) — before committing, since a corrupt or truncated GIF is a common two-pass-ffmpeg failure mode.

If Python 3 is available, run the bundled [GIF checker](scripts/check_demo.py)
from the target repository. Set `skill_root` to the canonical skill directory.

```sh
python3 "$skill_root/scripts/check_demo.py" docs/demo.gif --readme README.md --decode
```

Use the actual paths. Review any issue or warning. This checks the container,
the local embed and full FFmpeg decode. Still inspect readability and confirm
that the alt text accurately describes the action.

## Common failure modes

- **vhs renders a blank/black GIF**: usually `ttyd` isn't installed or isn't on PATH — vhs shells out to it to actually run the terminal. `vhs validate demo.tape` only parses tape syntax — it does not check `ttyd`/`ffmpeg` on PATH or verify `Require`d binaries (confirmed against vhs 0.11.0: a `Require`d binary missing from PATH passes `validate` and only fails at render time). Check directly with `ttyd --version` and `ffmpeg -version` before rendering.
- **Playwright video is 0 bytes or missing**: the recording wasn't finished. Call `await page.screencast.stop()`, or `await context.close()` when using `recordVideo`.
- **Playwright says `Video rendering requires ffmpeg binary`**: it uses its own ffmpeg, not the one on PATH. Run `npx playwright install ffmpeg`.
- **Text is widely spaced and in a serif font**: the tape's `FontFamily` isn't installed on this machine. Remove the line or add a `monospace` fallback.
- **`Wait` ends too early**: the pattern matched the command you typed instead of its output. See the `Wait` section in `references/tape-cookbook.md`.
- **vhs can't start its browser in a container or as root**: Chromium's sandbox may be blocked there. Only in a container you trust, set `VHS_NO_SANDBOX=1`.
- **GIF looks banded/posterized**: single-pass encode instead of the palettegen/paletteuse two-pass, or `--colors` set too low for a photo-real web capture (fine for terminal captures, bad for anything with gradients/photos).
- **File still too big after gifsicle**: check duration and fps before pushing `--lossy` past 60-80 — at that point you're better off cutting the recording shorter.
- **`invalid Set Theme "X": did you mean "Y"`**: vhs theme names are case-sensitive and don't always match the common name (confirmed on vhs 0.11.0: `Set Theme "Nord"` fails, the real entry is lowercase `nord`; `Set Theme "Monokai"` fails too, since only variants like `Monokai Pro` exist). `vhs validate` doesn't catch this — it only fails at render. Run `vhs themes | grep -i <name>` to get the exact string before setting it.
- **`gifsicle`/`agg` not installed**: this skill was hardened on a machine with `vhs`, `ffmpeg`, and Playwright but no `gifsicle` or `agg`. When gifsicle is missing, the fallback isn't a free win: adding an `Output demo.mp4` line alongside `Output demo.gif` and running the ffmpeg two-pass palette flow (Step 4) on the `.mp4` is worth trying, but verify it's actually smaller before using it — on the short, mostly-static terminal recording used for this repo's own `docs/demo.gif`, the mp4-round-trip result came out *larger* than vhs's direct GIF output (175KB vs. 126KB), because re-encoding through lossy video and rebuilding a palette from a video codec's compression artifacts loses more than it recovers for simple terminal captures. Compare both file sizes and keep the smaller one; don't assume the fallback helps.
- **`command not found` inside the recording for a tool you have installed**: on Windows with vhs 0.11.0, the recorded shell didn't get the caller's full PATH. On Linux with vhs 0.12.2 it did. If it happens, run `which <tool>` in a throwaway tape to confirm, then run `export PATH=...` in a hidden setup step. Don't use `Env PATH`: it also changes the PATH vhs uses to find `ttyd`.
- **Rendering a tape inside another vhs recording fails**: it crashed with `panic: write tcp ...: use of closed network connection` on vhs 0.11.0 (Windows) and hung until the `Wait` timed out on 0.12.2 (Linux). Render the inner GIF first as a separate step, then show the finished file with `cat` or `ls` in the tape you're recording.
