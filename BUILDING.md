# Building and Running wMass

## Prerequisites

-   **Python 3.8+**
-   **pip** (Python package installer)

## Installation

1.  **Clone the repository** (if you haven't already):
    ```bash
    git clone https://github.com/your-org/wMass.git
    cd wMass
    ```

2.  **Create a Virtual Environment** (Recommended):
    ```bash
    python3 -m venv venv
    source venv/bin/activate  # On Windows: venv\Scripts\activate
    ```

3.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

## Running the Application

To start the web server and open the app in your browser:

```bash
streamlit run app.py
```

## Configuration

-   The app currently runs on `localhost:8501` by default.
-   Dark mode is enforced via the Plotly template in `plotting.py` and Streamlit's default theme settings.

## Deployment

For deploying to production (e.g., Streamlit Community Cloud, Heroku, or internal server):
1.  Ensure `requirements.txt` is present.
2.  Set up the build command to `pip install -r requirements.txt`.
3.  Set the start command to `streamlit run app.py`.
