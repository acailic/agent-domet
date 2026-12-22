# From the repository root, with VHS 2, JetBrains Mono and AIvidi in .venv:
#   vhs docs/assets/demo.tape
# Check the live results before committing. Pick a street listed for tomorrow
# with "aividi struja latest --day sutra --text" and adjust the holiday year.

Output docs/assets/demo.gif

Set Shell "bash"
Set FontFamily "JetBrains Mono"
Set FontSize 22
Set Columns 90
Set Rows 18
Set LineHeight 1.2
Set Padding 32
Set WindowBar Colorful
Set Theme "Catppuccin Mocha"
Set TypingSpeed 28ms

# Only the scene titles are added here. The CLI prints every result live.
Hide
Type@1ms `export HOME="$(cd "$(mktemp -d)" && pwd -P)" PATH="$PWD/.venv/bin:$PATH" AIVIDI_LANG=sr AGENT_REACH_NO_UPDATE_CHECK=1 PS1='\[\e[1;32m\]$\[\e[0m\] '; unset NO_COLOR PROMPT_COMMAND`
Enter
Wait /^\$$/
Type@1ms `scene() { clear; printf '\033[1;38;2;255;138;92mAIvidi  \033[0;2m%s / 03    %s\033[0m\n\n\033[1m%s\033[0m\n\n' "$1" "$(date +%d.%m.%Y.)" "$2"; }`
Enter
Wait /^\$$/

# Start on a useful result even when a client only shows the first GIF frame.
Type@1ms `scene 01 "Da li sutra nestaje struja u Gružanskoj?"`
Enter
Wait /^\$$/
Type@1ms "aividi struja search Gružanska --day sutra --text"
Enter
Wait@60s /^\$$/
Show
Sleep 4500ms

Hide
Type@1ms `scene 02 "Kolika je plata senior backend developera?"`
Enter
Wait /^\$$/
Show
Type `aividi helloworld wage "senior backend developer" --text`
Sleep 250ms
Enter
Hide
Wait@60s /^\$$/
Show
Sleep 4500ms

Hide
Type@1ms `scene 03 "Kako da spojim četiri slobodna dana uz jedan dan odmora?"`
Enter
Wait /^\$$/
Show
Type "aividi praznici bridges --year 2027 --text"
Sleep 250ms
Enter
Hide
Wait@60s /^\$$/
Show
Sleep 5500ms
