"""python -m collector.reprocess: renormaliza todas as vagas brutas (SP-03 §2; DOC-07 §4)."""
import sys

from collector.normalize.run import main

if __name__ == "__main__":
    sys.exit(main(all_rows=True))
