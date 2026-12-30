# Example vhs tape for a generic CLI tool demo.
# Adapt the `your-cli` commands below to the tool you're actually demoing.
# Render with: vhs cli-demo.tape
# Check syntax without rendering: vhs validate cli-demo.tape
#
# FontFamily is left unset on purpose: a font missing on the machine that
# renders this falls back to badly spaced serif text without an error.

Output demo.gif
Output "/tmp/demo.txt"

Require your-cli

Set Shell "bash"
Set FontSize 20
Set Width 1200
Set Height 650
Set Theme "Dracula"
Set Padding 20
Set WindowBar Colorful
Set TypingSpeed 60ms

# Hidden setup: start from a clean directory without showing the cd/clear.
Hide
Type "cd /tmp/demo-project && clear"
Enter
Wait
Show

# Show the tool's help first so the viewer knows what they're looking at.
Type "your-cli --help"
Sleep 500ms
Enter
Wait
Sleep 3s

Hide
Type "clear"
Enter
Wait
Show

# Then walk through the core flow: init, do the thing, see the result.
# Wait ends when the prompt returns; the Sleep after it is reading time.
Type "your-cli init my-project"
Sleep 500ms
Enter
Wait
Sleep 1500ms

Type "cd my-project"
Sleep 500ms
Enter
Wait

Type "your-cli run"
Sleep 500ms
Enter
Wait@60s

# Hold on the final state so the GIF doesn't cut off mid-output,
# and so the loop point (end -> start) doesn't feel abrupt.
Sleep 4s
