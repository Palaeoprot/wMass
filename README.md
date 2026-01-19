# wMass (Web mMass)

**wMass** is a modern, web-based reimplementation of the classic mass spectrometry tool, **mMass**. Built with **Streamlit** and **Plotly**, it brings powerful visualization and analysis to the browser, with a focus on speed, aesthetics, and usability for centroid data.

## Key Features

### 📊 Modern Visualization
-   **Interactive Spectrum Viewer**: High-performance "stick" plots using `Plotly Scattergl` for rendering large datasets (100k+ peaks).
-   **Premium Dark Mode**: Sleek, high-contrast interface optimized for long analysis sessions.
-   **Mirror Plots**: Comparative "Butterfly" plots allowing direct comparison between observed spectra and theoretical models/reference databases.

### 🧪 Advanced Analysis
-   **Mass Accuracy Assessment**: 
    -   Interactive **Mass vs. Error** scatter plots (PPM or Da).
    -   Marginal histograms to visualize error distribution.
    -   Color-coded by gene family/marker type.
-   **Peak Identification**:
    -   Automatic matching of peaks against loaded reference databases (`.csv`).
    -   **Species Detection**: Auto-detects species metadata (e.g., "Bos", "Ovis") and displays relevant icons (🐄, 🐑).

### 📂 Flexible Data Support
-   **Robust Generic Parser**: Automatically detects column names (e.g., `mz`, `mass`, `m/z`, `intensity`, `int`).
-   **Supported Formats**:
    -   **CSV/TXT** (Generic, Rabin, XY Data)
    -   **mzML** (Standard open format)
    -   **JSON** (ZooMS Explorer compatibility)

## Getting Started

See [BUILDING.md](BUILDING.md) for installation and running instructions.

## Project Structure

-   `app.py`: Main Streamlit application entry point.
-   `plotting.py`: Advanced Plotly configuration for Spectra and Analytical plots.
-   `parsers.py`: Robust data ingestion logic with fuzzy column matching.
-   `requirements.txt`: Python dependencies.
