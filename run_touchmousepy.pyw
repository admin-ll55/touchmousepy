"""Background launcher.  Use run_touchmousepy.pyw for a console-free start."""
import sys, os
sys.path.append(os.getcwd())
from touchmousepy.__main__ import main

if __name__ == "__main__":
    main()
