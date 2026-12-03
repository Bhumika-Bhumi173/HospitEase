"""Root Streamlit entrypoint delegating cleanly to frontend/app.py (zero duplicated UI code)."""

from frontend.app import main

if __name__ == "__main__":
    main()
