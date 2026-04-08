"""Application entry point for the API server."""

from __future__ import annotations

from .main import app


def main() -> None:
    """Run the API server."""
    import uvicorn

    uvicorn.run("server.app:app", host="0.0.0.0", port=8000)


if __name__ == "__main__":
    main()
