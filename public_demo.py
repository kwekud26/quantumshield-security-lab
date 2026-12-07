"""Streamlit Community Cloud entry point for the synthetic-only public demo."""

import os


def main() -> None:
    os.environ["QUANTUMSHIELD_PUBLIC_DEMO"] = "1"
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    from app import main as render_app

    render_app()


if __name__ == "__main__":
    main()
