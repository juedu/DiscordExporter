"""Discord Log Exporter - Entry Point."""

import sys
import os

# Add project root to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main():
    from app import App
    app = App()
    app.run()


if __name__ == "__main__":
    main()
