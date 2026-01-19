import numpy as np
import pandas as pd
from pyteomics import mzml
import io

def parse_xy_data(file_obj):
    """
    Parses XY data (m/z, intensity) from a text file.
    Assumes whitespace separation.
    Returns a DataFrame with 'mz' and 'intensity' columns.
    """
    try:
        # Read as string to handle potential header issues manually if needed
        # But pandas read_csv is usually robust enough with robust separators
        df = pd.read_csv(file_obj, sep=r'\s+', header=None, comment='#')
        
        # Check if we have at least 2 columns
        if len(df.columns) < 2:
            return None
            
        df = df.iloc[:, :2]
        df.columns = ['mz', 'intensity']
        return df
    except Exception as e:
        print(f"Error parsing XY: {e}")
        return None

def parse_mzml_data(file_obj):
    """
    Parses the first spectrum from an mzML file.
    Returns a DataFrame with 'mz' and 'intensity' columns.
    """
    try:
        # Pyteomics mzml.read accepts a file path or file-like object
        # but for file-like objects (BytesIO from streamlit), we need to be careful
        # often it expects a path. Let's try reading from the object.
        # If it fails, we might need to save to a temp file.
        
        # Streamlit UpLoadedFile is a BytesIO-like object.
        # We might need to wrap it ensuring it has a read method, which it does.
        
        # Note: XML parsing can be slow. We only take the first spectrum for now 
        # as mMass usually deals with single merged spectra or we can add a selector later.
        
        with mzml.read(file_obj) as reader:
            for spectrum in reader:
                # Just take the first one for now
                mz = spectrum['m/z array']
                intensity = spectrum['intensity array']
                return pd.DataFrame({'mz': mz, 'intensity': intensity})
                
        return None
    except Exception as e:
        print(f"Error parsing mzML: {e}")
        return None

def parse_rabin_csv(file_path):
    """
    Parses a Rabin dataset CSV file. (Legacy wrapper around generic)
    """
    return parse_generic_csv(file_path)

def parse_generic_csv(file_obj):
    """
    Robust CSV parser that detects column names for mass and intensity.
    Returns DataFrame with normalized columns: 'mz', 'intensity', 'label', 'gene'.
    """
    try:
        df = pd.read_csv(file_obj)
        
        # Normalize columns
        df.columns = df.columns.str.lower().str.strip()
        
        # Column Mappings
        col_map = {
            'mz': ['mz', 'm/z', 'mass', 'observed_mass', 'mass/charge'],
            'intensity': ['intensity', 'int', 'i', 'abundance', 'area', 'height'],
            'label': ['label', 'id', 'name', 'sequence', 'peptide', 'identification'],
            'gene': ['gene', 'protein', 'group'],
            'species': ['species', 'organism', 'animal', 'sample_type']
        }
        
        rename_dict = {}
        for safe_col, variations in col_map.items():
            for v in variations:
                if v in df.columns:
                    rename_dict[v] = safe_col
                    break
        
        # Apply renaming
        df = df.rename(columns=rename_dict)
        
        # Check requirements
        if 'mz' not in df.columns or 'intensity' not in df.columns:
            # Fallback for headerless XY? logic handled in generic parse wrapper usually
            return None
            
        # Ensure numeric
        df['mz'] = pd.to_numeric(df['mz'], errors='coerce')
        df['intensity'] = pd.to_numeric(df['intensity'], errors='coerce').fillna(0)
        
        # Drop invalid masses
        df = df.dropna(subset=['mz'])
        
        return df
        
    except Exception as e:
        print(f"Error parsing Generic CSV: {e}")
        return None


def load_marker_database(filepath):
    """
    Loads the marker database CSV and returns a lookup dictionary.
    Returns: dict {sequence: {'mass': float, 'gene': str, 'id': str}}
    """
    try:
        df = pd.read_csv(filepath)
        # Verify required columns exist
        required_cols = ['sequence', 'modified_mass', 'gene']
        if not all(col in df.columns for col in required_cols):
            return None
        
        # Create lookup dict based on sequence (stripping whitespace)
        # Using sequence as key assuming it's unique enough for matching labels in JSON
        db = {}
        for _, row in df.iterrows():
            seq = str(row['sequence']).strip()
            if seq and seq != 'nan':
                db[seq] = {
                    'mass': float(row['modified_mass']),
                    'gene': row['gene'],
                    'id': row.get('marker_id', 'Unknown')
                }
        return db
    except Exception as e:
        print(f"Error loading database: {e}")
        return None
