"""CLI entry point."""

from generate_alien_flp import generate

if __name__ == "__main__":
    path = generate()
    print(f"Wrote {path} ({path.stat().st_size} bytes)")
