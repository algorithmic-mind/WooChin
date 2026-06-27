"""نقطهٔ ورود اصلی برنامهٔ WooChin (رابط گرافیکی).

اجرا::

    python -m woochin
    # یا
    python -m woochin.main
"""

from __future__ import annotations

import sys


def main() -> int:
    from woochin.ui.app import run

    return run()


if __name__ == "__main__":
    sys.exit(main())
