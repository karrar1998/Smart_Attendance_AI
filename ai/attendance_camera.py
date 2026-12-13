"""Backward-compatible entry point for the attendance camera worker."""

from face_detection import main


if __name__ == "__main__":
    raise SystemExit(main())
