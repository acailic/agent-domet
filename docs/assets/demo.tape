# Terminal demo for the README. Record it from the repository root with:
#   vhs docs/assets/demo.tape
# Needs vhs and ttyd (brew install vhs ttyd) and the editable install in .venv.

Output docs/assets/demo.gif

Set Shell "bash"
Set FontSize 15
Set Width 1180
Set Height 760
Set Padding 18
Set Theme "Catppuccin Mocha"
Set TypingSpeed 35ms

# A clean, temporary home: no saved state, no update notice, nothing personal.
Hide
Type `export HOME="$(cd "$(mktemp -d)" && pwd -P)" PATH="$PWD/.venv/bin:$PATH" AGENT_REACH_LANG=sr AGENT_REACH_NO_UPDATE_CHECK=1 PS1='$ '`
Enter
Wait /^\$$/
Type "clear"
Enter
Wait /^\$$/
Show

Type "aividi briefing --city Beograd --source netokracija --news 2 --text"
Sleep 300ms
Enter
Hide
Wait@60s /^\$$/
Show
Sleep 6s

Type "clear"
Enter
Wait /^\$$/

Type "aividi praznici next --limit 3 --text"
Sleep 300ms
Enter
Hide
Wait@60s /^\$$/
Show
Sleep 1500ms

Type "aividi praznici bridges --year 2027 --text"
Sleep 300ms
Enter
Hide
Wait@60s /^\$$/
Show
Sleep 4s

Type "clear"
Enter
Wait /^\$$/

Type "aividi sport team zvezda --sport fudbal --text"
Sleep 300ms
Enter
Hide
Wait@60s /^\$$/
Show
Sleep 4s

Type "aividi sport table --limit 4 --text"
Sleep 300ms
Enter
Hide
Wait@60s /^\$$/
Show
Sleep 5s
