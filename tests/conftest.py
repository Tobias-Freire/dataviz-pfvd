import sys
from pathlib import Path

# Permite "import radar" sem instalar o pacote.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
