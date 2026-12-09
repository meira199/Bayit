"""Local entry point. Run `python run.py --demo` for a populated portfolio demo."""
import argparse
from pathlib import Path
from bayit import create_app

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Bayit · roommate bills")
    parser.add_argument("--demo", action="store_true", help="Use a separate demo database")
    parser.add_argument("--port", type=int, default=5050)
    args = parser.parse_args()
    config = {"DEMO": args.demo}
    if args.demo:
        config["DATABASE"] = str(Path(__file__).parent / "instance" / "demo.sqlite3")
    app = create_app(config)
    app.run(host="127.0.0.1", port=args.port, debug=False)
