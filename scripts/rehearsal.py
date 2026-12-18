"""Keep drill resets and retention sweeps away from the participant trial."""

from backend import main

main.db = "rehearsal-public52.db"
app = main.app
