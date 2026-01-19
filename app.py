import streamlit as st
import pandas as pd
import numpy as np
import os
import parsers
import plotting

st.set_page_config(page_title="wMass Analysis", layout="wide", page_icon="📉")

def init_session_state():
    if 'data' not in st.session_state:
        st.session_state['data'] = None
    if 'filename' not in st.session_state:
        st.session_state['filename'] = ""

def setup_sidebar():
    st.sidebar.title("wMass Control")
    
    # 1. File Upload
    uploaded_file = st.sidebar.file_uploader("Upload Data", type=['txt', 'csv', 'mzml', 'json'])
    
    # 2. Manual Markers
    st.sidebar.divider()
    st.sidebar.subheader("Annotations")
    default_markers = "Collagen Type I, 1200.5\nCollagen Type II, 1350.2"
    marker_input = st.sidebar.text_area("Custom Markers (Name, Mass)", value=default_markers, height=100)
    
    # 3. Database
    st.sidebar.divider()
    st.sidebar.subheader("Reference DB")
    default_db_path = "/home/matthew/Documents/GitHub/_ZooMS/SEQUENCES/gene_families/collagens/golden_marker_database.csv"
    db_path = st.sidebar.text_input("Path", value=default_db_path)
    
    db = None
    if st.sidebar.button("Load Database"):
        if os.path.exists(db_path):
            db = parsers.load_marker_database(db_path)
            if db:
                st.session_state['marker_db'] = db
                st.sidebar.success(f"Loaded {len(db)} entries")
            else:
                st.sidebar.error("Invalid DB format")
        else:
            st.sidebar.error("File not found")
            
    if 'marker_db' in st.session_state:
        st.sidebar.caption(f"✓ DB Active: {len(st.session_state['marker_db'])} sequences")
        
    return uploaded_file, marker_input

def load_data(uploaded_file):
    """
    Centralized data loading logic.
    Returns: DataFrame or None, Status Message
    """
    if uploaded_file is None:
        return None, "Waiting for file..."
        
    fname = uploaded_file.name.lower()
    df = None
    
    try:
        if fname.endswith('.mzml'):
            df = parsers.parse_mzml_data(uploaded_file)
        elif fname.endswith('.json'):
            # JSON upload logic (custom for ZooMS explorer or simple Peak Lists)
            import json
            data = json.load(uploaded_file)
            # Handle standardized JSON structure if needed, or simple list
            # For now assume it might be the explorer structure or list of dicts
            pass # TODO: Implement robust JSON support if needed, focusing on CSV for now per user request
        else:
            # CSV / TXT
            # Try generic parser first
            uploaded_file.seek(0)
            df = parsers.parse_generic_csv(uploaded_file)
            
            if df is None:
                # Setup for fallback XY parser
                uploaded_file.seek(0)
                df = parsers.parse_xy_data(uploaded_file)
                
        if df is not None:
            return df, f"Successfully loaded {len(df)} points from {uploaded_file.name}"
        else:
            return None, "Failed to parse file format."
            
    except Exception as e:
        return None, f"Error: {str(e)}"

def parse_manual_markers(text):
    markers = []
    for line in text.split('\n'):
        if ',' in line:
            parts = line.split(',')
            try:
                name = parts[0].strip()
                mass = float(parts[1].strip())
                markers.append({'name': name, 'mz': mass})
            except:
                pass
    return markers

def get_species_icon(species_name):
    """Returns an emoji icon for a given species name."""
    s = str(species_name).lower()
    if 'bos' in s or 'cow' in s or 'bovine' in s: return '🐄'
    if 'ovis' in s or 'sheep' in s: return '🐑'
    if 'capra' in s or 'goat' in s: return '🐐'
    if 'cerv' in s or 'deer' in s: return '🦌'
    if 'equus' in s or 'horse' in s: return '🐎'
    if 'sus' in s or 'pig' in s: return '🐖'
    if 'homo' in s or 'human' in s: return '🧑'
    if 'elephant' in s or 'loxodonta' in s: return '🐘'
    return '🧬'

def render_plots(df, manual_markers):
    """Render all distinct plots based on available data columns."""
    
    # --- Metadata Header ---
    # Display icons and key info if available in the first row or filename
    st.divider()
    
    # Try to infer species for Icon
    inferred_species = "Unknown"
    if 'gene' in df.columns:
        # Check if gene column implies species or just family? 
        # Usually gene=COL1A1, but maybe we have a 'species' column from CSV?
        pass # generic parser doesn't map 'species' yet, let's add checking
    
    # If the dataframe has a 'species' column (custom or parsed), use it
    current_icon = '📉'
    header_text = f"Dataset: {st.session_state.get('filename', 'Unknown')}"
    
    if 'species' in df.columns:
        sp = df['species'].iloc[0]
        current_icon = get_species_icon(sp)
        header_text += f" | Species: {sp} {current_icon}"
    
    st.markdown(f"### {current_icon} {header_text}")
    
    # Show extensive metadata if available (e.g. from Rabin CSV columns)
    meta_cols = [c for c in df.columns if c not in ['mz', 'intensity', 'x', 'y']]
    if meta_cols:
        # Just show the first row's metadata as a quick summary
        meta_row = df.iloc[0][meta_cols].to_dict()
        # Filter out boring ones
        meta_row = {k:v for k,v in meta_row.items() if str(v) != 'nan' and k not in ['scan', 'rt']}
        if meta_row:
            cols = st.columns(len(meta_row))
            for i, (k, v) in enumerate(meta_row.items()):
                if i < 4: # Limit to 4 key items
                    cols[i].metric(k.title(), str(v))

    # --- 1. Main Spectrum (Mirror Plot) ---
    st.subheader("Mass Spectrum Analysis")
    
    # Prepare Identification Markers
    json_markers = []
    if 'gene' in df.columns or 'label' in df.columns:
        # Convert DF rows to marker dicts
        for _, row in df.iterrows():
            m = {'m': row['mz'], 'i': row['intensity']}
            if 'label' in row: m['l'] = str(row['label'])
            if 'gene' in row: m['g'] = str(row['gene'])
            json_markers.append(m)

    # Theoretical Spectrum (for Mirror Plot)
    theoretical_df = None
    if 'marker_db' in st.session_state:
        # Generate theoretical spectrum from DB
        # Create a simple DF with M/Z and default intensity
        # We filter to only show markers relevant to the loaded species? 
        # Or just show ALL DB markers? User asked for "predicted plot based upon the sequence".
        # If we don't know the exact sequence, showing the whole DB might be too much clutter?
        # Let's show all for now as a "Reference", or filter if we knew identifiers.
        
        # Better approach: If we have identifications (json_markers matches), only show those?
        # No, mirror plot usually shows what SHOULD be there.
        
        db_entries = []
        for k, v in st.session_state['marker_db'].items():
            db_entries.append({'mz': v['mass'], 'intensity': 100}) # Uniform intensity
            
        if db_entries:
            theoretical_df = pd.DataFrame(db_entries)

    fig_spec = plotting.plot_spectrum(
        df, 
        annotations=manual_markers, 
        json_markers=json_markers,
        mirror_df=theoretical_df
    )
    st.plotly_chart(fig_spec, use_container_width=True)
    
    # --- 2. Error Plot ---
    
    has_db = 'marker_db' in st.session_state
    has_labels = 'label' in df.columns
    
    if has_db and has_labels:
        st.markdown("---")
        c1, c2 = st.columns([3, 1])
        with c1:
            st.subheader("Mass Accuracy Analysis")
        with c2:
            mode = st.radio("Error Mode", ["ppm", "da"], horizontal=True)
            
        fig_err = plotting.plot_mass_error(json_markers, st.session_state['marker_db'], error_mode=mode)
        st.plotly_chart(fig_err, use_container_width=True)
    elif not has_db and has_labels:
        st.info("💡 Load a Reference Database to enable Mass Accuracy (PPM/Da) plotting.")

def main():
    init_session_state()
    
    # Layout
    uploaded_file, marker_text = setup_sidebar()
    manual_markers = parse_manual_markers(marker_text)
    
    st.title("wMass Visualization")
    
    if uploaded_file:
        df, msg = load_data(uploaded_file)
        
        if df is not None:
            st.success(msg)
            render_plots(df, manual_markers)
            
            with st.expander("Inspect Data"):
                st.dataframe(df)
        else:
            st.error(msg)
    else:
        st.info("👋 Welcome! Upload a CSV or mzML file to begin.")
        st.markdown("""
        **Supported CSV Columns (Auto-detected):**
        * **Mass**: `mz`, `mass`, `m/z`
        * **Intensity**: `intensity`, `int`, `abundance`
        * **Optional**: `label`, `gene`
        """)

if __name__ == "__main__":
    main()
