# VHS Tape Cookbook

A fuller reference for writing `.tape` files for [vhs](https://github.com/charmbracelet/vhs). Commands below were checked against vhs 0.11.0 and 0.12.2. For anything newer, use the [vhs README](https://github.com/charmbracelet/vhs#vhs-command-reference). `vhs new some-file.tape` also prints a reference, but it leaves out several commands, including `Wait`, `Env`, `Source`, `Screenshot` and `Copy`/`Paste`.

## File shape

Every `.tape` file is a flat list of commands, executed top to bottom. `Output` and `Set` commands are usually grouped at the top, then the recorded actions follow.

```tape
Output demo.gif

Set Shell "bash"
Set FontSize 18
Set Width 1200
Set Height 600
Set Theme "Dracula"
Set TypingSpeed 60ms
Set Padding 20

Type "echo hello"
Enter
Sleep 2s
```

## Output

```tape
Output demo.gif      # animated GIF
Output demo.mp4       # MP4 video
Output demo.webm      # WebM video
Output demo.txt       # terminal text, for checking what was recorded
```

Put quotes around absolute paths (`Output "/tmp/demo.txt"`); without them the tape fails to parse. You can list more than one `Output` line to render multiple formats from a single recording in one run.

## Settings (`Set ...`)

Put these straight after `Output` and `Require`, before every other command. They configure the terminal vhs launches. A `Set` that comes later, even after an `Env` line, is skipped with a `WARN: ... has been ignored` message and the render still exits 0. Only `Set TypingSpeed` works mid-tape.

| Command | Purpose |
|---|---|
| `Set Shell "bash"` | Shell to run inside the recorded terminal |
| `Set FontSize <number>` | Terminal font size in px |
| `Set FontFamily "<name>"` | Terminal font family. Usually best left out: if the font is missing, vhs falls back to widely spaced serif text without an error. Accepts a list, so end it with a fallback: `"Fira Code, monospace"` |
| `Set Width <number>` / `Set Height <number>` | Terminal window size in px |
| `Set LetterSpacing <float>` | Font tracking |
| `Set LineHeight <float>` | Font line height |
| `Set Theme "<name>"` or a JSON object | Color theme — run `vhs themes` for the full list (348 on vhs 0.11.0, including `Dracula`, `nord`, `Monokai Pro`, `Catppuccin Mocha`, `GitHub Dark`). Names are case-sensitive and often don't match the tool's own casing or naming — `Set Theme "Nord"` and `Set Theme "Monokai"` both fail at render time (not caught by `vhs validate`); confirm the exact string with `vhs themes \| grep -i <name>` first |
| `Set Padding <number>` | Inner padding around the terminal content |
| `Set Margin <number>` | Outer margin (needs `MarginFill` to be visible) |
| `Set MarginFill "<file|#hex>"` | Color or image to fill the margin with |
| `Set BorderRadius <number>` | Rounds the terminal window corners |
| `Set WindowBar <type>` | Adds a fake window title bar: `Rings`, `RingsRight`, `Colorful`, `ColorfulRight` |
| `Set WindowBarSize <number>` | Height of the window bar in px (default 40) |
| `Set Framerate <number>` | Capture framerate. With vhs 0.12.2 and ffmpeg 6.1, output was 25 fps at both 10 and 50; lower it afterwards with ffmpeg (main `SKILL.md`, Step 4) |
| `Set CursorBlink false` | Stops the cursor blinking, so a still screen adds fewer changed frames |
| `Set WaitTimeout <time>` | Default timeout for `Wait` (15s if unset) |
| `Set WaitPattern /<regex>/` | Default pattern for a bare `Wait` (`/>$/` if unset) |
| `Set PlaybackSpeed <float>` | Speed multiplier applied to the final render (e.g. `2` renders at 2x speed) |
| `Set LoopOffset <float>%` | Shifts which frame the GIF loop starts on — useful so the loop point doesn't visibly jump |
| `Set TypingSpeed <time>` | Per-keystroke delay for `Type` commands, default `50ms` |

## Typing and keys

```tape
Type "your-cli --help"          # types the string at the current TypingSpeed
Type@100ms "slow and clear"      # override typing speed for this one command
Enter                            # press Enter
Enter 3                          # press Enter 3 times
Backspace 5                      # delete 5 characters
Tab
Space
Left / Right / Up / Down
PageUp / PageDown
Escape
Delete
Insert
Ctrl+C                           # modifier + key
```

Every key command accepts an optional `@<time>` and an optional trailing repeat count: `Key[@<time>] [count]`. The `@<time>` is not a delay before the key: vhs presses the key, then waits `<time>` after each press, so it sets the interval between repeats (the default is the current `TypingSpeed`). `Backspace@200ms 5` deletes one character every 200ms. For a pause before a key, put a `Sleep` before it.

## Timing and waiting

```tape
Wait                                  # until the last line matches the prompt (/>$/)
Wait@60s                              # same, with a longer timeout than the default 15s
Wait+Screen@30s /(?m)^Build complete/ # until a line of output starts with this text
Sleep 2s                              # keep recording for a fixed time (ms or s)
```

Use `Wait` for how long a command takes and `Sleep` for how long people need to read. If a `Wait` times out, vhs prints the screen contents, exits 1 and writes no GIF. That's what you want: the demo broke, and you found out before publishing it.

Things that catch people out with `Wait` patterns:

- **The command you typed is on the screen too.** After `Type "make && echo Done"`, `Wait+Screen /Done/` matches the typed command at once and the recording stops early, with exit 0. Anchor the pattern to the start of an output line: `/(?m)^Done/`.
- **`^` and `$` need `(?m)` with `+Screen`.** Without it they match only the start and end of the whole screen, so `/^Done/` times out.
- **Bare `Wait` expects vhs's own `> ` prompt.** If your tape shows a different prompt, or runs a TUI or a server, set `WaitPattern` or pass a pattern.

## Hiding setup

Use `Hide` / `Show` to run commands that shouldn't appear in the final recording — clearing the terminal, `cd`-ing into a demo directory, seeding fixture data, sourcing a `.env`. If `Hide` is the first command after the settings, vhs starts recording only at `Show`:

```tape
Hide
Type "cd demo-project && clear"
Enter
Wait
Show

Type "your-cli run"
Enter
Wait
Sleep 3s
```

Anything between `Hide` and `Show` still executes, it just isn't captured. This is the standard way to get a demo that starts clean without needing a separate throwaway setup script.

## Scrolling

```tape
ScrollUp 3
ScrollDown 3
```

Useful when a command produces more output than fits the terminal height and you want to show the reader scrolling through it, rather than just letting it fly by.

## Screenshots mid-recording

```tape
Screenshot step-1.png
```

Grabs a still PNG at that point in the tape — handy for pulling a poster frame for the README's `<img>` fallback, or for docs screenshots reusing the same script as the GIF.

## Environment variables

```tape
Env NO_COLOR "1"
Env API_URL "http://localhost:4000"
```

Put `Env` lines after all `Set` lines. `Env` changes vhs's own environment too, so don't set `PATH` with it unless the new value still includes `ttyd` and `ffmpeg`. Never put a real key in one: the tape gets committed. Give the demo a fake key or a local mock instead.

## Requiring dependencies

```tape
Require your-cli
Require git
```

Fails fast with a clear error if a program the tape depends on isn't on PATH, instead of silently recording a "command not found" into the GIF.

## Multi-command flows

A realistic tape mixes hidden setup, paced typing, and sleeps long enough to read the output:

```tape
Output demo.gif

Set Shell "bash"
Set FontSize 20
Set Width 1200
Set Height 650
Set Theme "Dracula"
Set Padding 20
Set WindowBar Colorful

Require your-cli

Hide
Type "cd /tmp/demo && clear"
Enter
Wait
Show

Type "your-cli init my-project"
Sleep 500ms
Enter
Wait
Sleep 1500ms

Type "cd my-project && your-cli build"
Sleep 500ms
Enter
Wait@60s
Sleep 2s

Type "your-cli run"
Sleep 500ms
Enter
Wait
Sleep 4s
```

Note the `Sleep 500ms` before each `Enter` — it separates "typing finished" from "command submitted" visually, which reads more naturally than an instant Enter right after the last character.

## Typing cadence guidance

- `Set TypingSpeed 40ms`-`80ms` reads as natural human typing. Below ~30ms starts to look like a screen-recording bug (too smooth); above ~120ms feels slow to watch.
- For a long command you don't want the viewer to read character-by-character (a URL, a generated ID), use `Type@10ms` to blast it in fast, so the pacing stays on the parts worth reading.
- Prefer fewer, more deliberate commands over many small ones. Three or four commands with real Sleep time between them makes a better demo than ten commands typed in a blur.

## Validating before you render

```
vhs validate demo.tape
```

Parses the tape and checks syntax without actually rendering — the fastest way to catch a typo before spending render time. It does **not** check `Require`d binaries or whether `ttyd`/`ffmpeg` are on PATH (confirmed against vhs 0.11.0: a tape with `Require some-binary-not-on-path` still passes `validate` and only fails when actually rendered). Check dependencies directly (`ttyd --version`, `ffmpeg -version`, or whatever `Require` names) before rendering if you're unsure they're installed.

## Installing vhs

| Platform | Command |
|---|---|
| macOS | `brew install vhs` |
| Windows | `scoop install vhs` (also installs `ttyd`/`ffmpeg` as dependencies) or `winget install charmbracelet.vhs` |
| Debian/Ubuntu | Not in the default apt repos — add charm's repo first: `curl -fsSL https://repo.charm.sh/apt/gpg.key \| sudo gpg --dearmor -o /etc/apt/keyrings/charm.gpg`, then `echo "deb [signed-by=/etc/apt/keyrings/charm.gpg] https://repo.charm.sh/apt/ * *" \| sudo tee /etc/apt/sources.list.d/charm.list`, then `sudo apt update && sudo apt install vhs ffmpeg`. Install `ttyd` separately from its [GitHub releases](https://github.com/tsl0922/ttyd/releases) — apt doesn't carry it. |
| Arch | `pacman -S vhs` |
| Nix | `nix-env -iA nixpkgs.vhs` |
| Go (any OS) | `go install github.com/charmbracelet/vhs@latest` |
| Docker | `docker run --rm -v $PWD:/vhs ghcr.io/charmbracelet/vhs demo.tape` |

vhs shells out to **ttyd** (to run the actual terminal) and **ffmpeg** (to encode the output) — both need to be on PATH even if you installed vhs itself successfully. If a rendered GIF comes out blank, that's the first thing to check.

## Fallback: asciinema + agg

If vhs isn't installable on the target machine (locked-down CI, unsupported platform), record a live terminal session with [asciinema](https://asciinema.org/) and convert it with [agg](https://github.com/asciinema/agg):

```bash
asciinema rec demo.cast
# ... do the demo interactively ...
# Ctrl+D or `exit` to stop recording

agg demo.cast demo.gif \
  --theme monokai \
  --font-size 16 \
  --speed 1.5 \
  --idle-time-limit 2 \
  --fps-cap 15
```

Flags confirmed against agg's official docs (not run locally in this environment — verify against `agg --help` on the target machine before relying on exact defaults):

- `--theme <name>` — built-in themes include `asciinema`, `dracula`, `monokai`, `github-dark`, `github-light`, `nord`, `solarized-dark`/`solarized-light`, `gruvbox-dark`, `kanagawa`, and more.
- `--font-family`, `--font-size`, `--line-height` — text rendering controls.
- `--speed <float>` — playback speed multiplier.
- `--fps-cap <number>` — caps output frame rate (use this to hit the 10-15fps guidance from the main SKILL.md).
- `--idle-time-limit <seconds>` — caps how long any pause in the recording is allowed to run, so dead air (thinking time while recording) doesn't bloat the GIF.
- `--last-frame-duration <seconds>` — how long the final frame holds before the GIF loops.
- `--cols` / `--rows` — override terminal geometry when re-rendering.
- `--renderer <swash|resvg>` — text rendering backend, `swash` is the default.
- `--no-loop` — disable GIF looping.

Trade-off versus vhs: an asciinema recording is a live take, not a script — there's no re-runnable source of truth to regenerate the demo later when the tool's output changes. Use vhs whenever it's available; treat this as the fallback it is.
