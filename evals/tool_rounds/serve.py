"""Experiment-only launcher: raise the Professor's tool-loop cap in-process, then serve. Never the default."""
import os
import sys

sys.path.insert(0, os.getcwd())  # /srv, the image WORKDIR
import uvicorn
from prototype.api import professor

professor.LOOP_MAX_CALLS = int(os.environ["EXP_LOOP_MAX_CALLS"])
professor.LOOP_MAX_TOOLS = int(os.environ["EXP_LOOP_MAX_TOOLS"])
print("EXP loop cap", professor.LOOP_MAX_CALLS, professor.LOOP_MAX_TOOLS, flush=True)
uvicorn.run("prototype.api.main:app", host="0.0.0.0", port=8000)
