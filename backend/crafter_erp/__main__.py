"""允许以 python -m crafter_erp 方式运行 CLI"""

from .cli.app import app

if __name__ == "__main__":
    app()
