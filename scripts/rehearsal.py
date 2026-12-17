"""Keep drill resets and retention sweeps away from the participant trial."""

from backend import main

main.db = "rehearsal.db"
app = main.app
