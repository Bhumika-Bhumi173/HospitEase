"""Clean HealthTech visual design (blue, crisp white, and subtle green) for HospitEase."""

from __future__ import annotations

import streamlit as st


def inject_global_css() -> None:
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

        html, body, [class*="css"] {
            font-family: 'Inter', 'Segoe UI', sans-serif;
        }

        .he-hero {
            background: linear-gradient(135deg, #064e6e 0%, #0b6e99 58%, #0f8b7d 100%);
            color: #ffffff;
            padding: 24px 28px;
            border-radius: 16px;
            box-shadow: 0 8px 24px rgba(6, 78, 110, 0.14);
            margin-bottom: 16px;
        }
        .he-hero h1 {
            margin: 0;
            font-size: 2.05rem;
            font-weight: 800;
            letter-spacing: -0.4px;
            color: #ffffff;
        }
        .he-hero p {
            margin: 5px 0 0 0;
            font-size: 1rem;
            color: #e6f7fc;
        }

        .he-card {
            background: #ffffff;
            border: 1px solid #d7e7f2;
            border-radius: 14px;
            padding: 16px 18px;
            box-shadow: 0 2px 10px rgba(15, 58, 84, 0.04);
            margin-bottom: 12px;
        }
        .he-card-title {
            font-size: 1.06rem;
            font-weight: 700;
            color: #0b4f6c;
            margin-bottom: 4px;
        }

        .he-badge {
            display: inline-block;
            padding: 3px 10px;
            border-radius: 999px;
            font-size: 12px;
            font-weight: 600;
            margin-right: 6px;
            margin-top: 4px;
        }
        .he-badge-green { background: #e8f8f0; color: #0f6d3f; border: 1px solid #b5e6cb; }
        .he-badge-blue  { background: #e8f4fc; color: #0b5d88; border: 1px solid #bdddf2; }
        .he-badge-amber { background: #fff5e4; color: #9a5b00; border: 1px solid #f5d298; }
        .he-badge-red   { background: #fdeaea; color: #a61b1b; border: 1px solid #f3b8b8; }

        .he-sos-bar {
            background: linear-gradient(90deg, #b71c1c, #d32f2f);
            color: #ffffff;
            padding: 10px 16px;
            border-radius: 12px;
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            justify-content: space-between;
            gap: 10px;
            margin-bottom: 14px;
            box-shadow: 0 3px 12px rgba(183, 28, 28, 0.22);
        }
        .he-sos-btn {
            background: #ffffff;
            color: #b71c1c !important;
            font-weight: 800;
            padding: 6px 14px;
            border-radius: 8px;
            text-decoration: none !important;
            display: inline-block;
            font-size: 13.5px;
        }

        .he-queue-box {
            background: linear-gradient(135deg, #f0f9ff 0%, #e6f7f2 100%);
            border: 1.5px solid #0b6e99;
            border-radius: 14px;
            padding: 16px;
            text-align: center;
        }
        .he-token-num {
            font-size: 2.2rem;
            font-weight: 800;
            color: #064e6e;
            line-height: 1.1;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
