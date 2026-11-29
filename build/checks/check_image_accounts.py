#!/usr/bin/env python3
"""Entry point of the image checker; the checks live in the image_accounts package next to it.

Usage: check_image_accounts.py IMAGE [options]  (see --help, or image_accounts/cli.py)
"""

import sys

from image_accounts.cli import main

if __name__ == "__main__":
    sys.exit(main())
