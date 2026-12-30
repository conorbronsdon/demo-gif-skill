# Records docs/demo.gif for the README. Shows the skill's core loop: write a
# small .tape and check the rendered output's file size against the skill's
# own <8MB budget (see SKILL.md Step 4).
#
# Two things this tape deliberately does NOT do, both discovered while
# building this demo and filed as fixes in SKILL.md's failure modes:
#
# 1. It does not invoke `vhs` live inside the recorded shell. On Windows with
#    vhs 0.11.0, `vhs validate ...` inside a recording failed with "bash: vhs:
#    command not found" even though vhs was on PATH in the invoking terminal.
#    (On Linux with vhs 0.12.2 the recorded shell does get the caller's PATH.)
# 2. Separately, actually nesting a full `vhs <file>.tape` render inside
#    another vhs recording (tried before discovering #1) reproducibly
#    crashes vhs's browser-automation layer: `panic: write tcp ...: use of
#    closed network connection` in go-rod — the inner and outer chromedp
#    sessions collide. On vhs 0.12.2 (Linux) the inner render hangs instead.
#
# docs/sample.gif is therefore pre-rendered for real (`vhs docs/sample.tape`,
# run separately, before this recording) and committed alongside this tape,
# so the size `ls -la` shows below is a real, reproducible, checkable number
# — not a live nested render, but not fabricated either.
#
# FontFamily is left unset on purpose. This tape used to ask for Consolas, which
# only exists on Windows; elsewhere it rendered as widely spaced serif text.
#
# Regenerate (from the repo root; docs/sample.gif must already exist):
#   vhs docs/demo.tape
#   gifsicle -O3 --lossy=30 --colors 64 -b docs/demo.gif
Output docs/demo.gif

Require cat
Require ls

Set Shell "bash"
Set FontSize 20
Set Width 1000
Set Height 560
Set Theme "Dracula"
Set Padding 20
Set WindowBar Colorful
Set TypingSpeed 55ms

Hide
Type "clear"
Enter
Wait
Show

Type "cat docs/sample.tape"
Sleep 500ms
Enter
Wait
Sleep 5s

Type "ls -la docs/sample.gif"
Sleep 500ms
Enter
Wait
Sleep 4500ms
