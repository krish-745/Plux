"""Regenerate the checked-in scenarios from their seeds."""
import json
from pathlib import Path
from engine import scenarios

if __name__ == '__main__':
    Path(__file__).with_name('scenarios.json').write_text(json.dumps(scenarios(), indent=2) + '\n', encoding='utf-8', newline='\n')
