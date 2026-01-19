import plotly.graph_objects as go
import pandas as pd

def plot_spectrum(df, annotations=None, json_markers=None, mirror_df=None):
    """
    Creates an interactive plot of the mass spectrum.
    df: DataFrame with 'mz' and 'intensity' columns (Top plot).
    mirror_df: Optional DataFrame with 'mz' and 'intensity' columns (Bottom/Mirror plot).
    annotations: List of dicts {'mz': float, 'name': str, 'color': str}
    json_markers: List of dicts {'m': float, 'i': float, 'l': str, 'g': str}
    """
    fig = go.Figure()
    
    # helper to create stick path
    def create_sticks(data_df, inverted=False):
        data_df = data_df.sort_values('mz')
        mz_vals = data_df['mz'].values
        int_vals = data_df['intensity'].values
        
        if inverted:
            int_vals = -np.abs(int_vals) # Ensure negative
            
        n_p = len(mz_vals)
        x_s = np.empty(n_p * 3)
        x_s[0::3] = mz_vals
        x_s[1::3] = mz_vals
        x_s[2::3] = np.nan
        
        y_s = np.empty(n_p * 3)
        y_s[0::3] = 0
        y_s[1::3] = int_vals
        y_s[2::3] = np.nan
        
        # Original points for markers
        return x_s, y_s, mz_vals, int_vals

    import numpy as np

    # 1. Main Spectrum (Top)
    x_top, y_top, mz_top, int_top = create_sticks(df, inverted=False)
    
    fig.add_trace(go.Scattergl(
        x=x_top, 
        y=y_top,
        mode='lines',
        name='Observed Spectrum',
        line=dict(color='#00FFAA', width=1), # Neon Cyan/Green
        hoverinfo='skip'
    ))
    
    # Invisible markers for top
    fig.add_trace(go.Scattergl(
        x=mz_top,
        y=int_top,
        mode='markers',
        name='Observed Peaks',
        marker=dict(size=1, color='#00FFAA', opacity=0),
        hovertemplate="<b>Observed</b><br>m/z: %{x:.2f}<br>Int: %{y:.2f}<extra></extra>"
    ))

    # 2. Mirror Spectrum (Bottom)
    if mirror_df is not None and not mirror_df.empty:
        x_bot, y_bot, mz_bot, int_bot = create_sticks(mirror_df, inverted=True)
        
        fig.add_trace(go.Scattergl(
            x=x_bot, 
            y=y_bot,
            mode='lines',
            name='Reference Spectrum',
            line=dict(color='#FF5555', width=1), # Neon Red
            hoverinfo='skip'
        ))
        
        # Markers for bottom
        fig.add_trace(go.Scattergl(
            x=mz_bot,
            y=int_bot,
            mode='markers',
            name='Reference Peaks',
            marker=dict(size=1, color='#FF5555', opacity=0),
            hovertemplate="<b>Reference</b><br>m/z: %{x:.2f}<br>Int: %{y:.2f}<extra></extra>" # Show raw (potentially negative) or format?
        ))

    # Add JSON markers (bulk efficient plotting)
    if json_markers:
        mx = [m['m'] for m in json_markers]
        my = [m.get('i', df['intensity'].max()*0.5) for m in json_markers] # Fallback to mid-height if 'i' missing
        mtext = [f"<b>{m.get('g','?')}</b><br>{m.get('l','?')}" for m in json_markers]
        
        fig.add_trace(go.Scattergl(
            x=mx, 
            y=my,
            mode='markers',
            name='Identifications',
            marker=dict(color='#FFDD00', symbol='triangle-down', size=10, line=dict(color='black', width=1)),
            text=mtext,
            hoverinfo='text+x'
        ))
    
    # Add annotations if provided
    if annotations:
        for ann in annotations:
            # Add a vertical line
            fig.add_vline(
                x=ann['mz'], 
                line_width=1, 
                line_dash="dash", 
                line_color=ann.get('color', 'red')
            )
            # Add a text label
            fig.add_annotation(
                x=ann['mz'],
                y=df['intensity'].max() * 0.9, # Place near top
                text=ann['name'],
                showarrow=False,
                yshift=10,
                textangle=-90
            )

    fig.update_layout(
        title="Mass Spectrum",
        xaxis_title="m/z",
        yaxis_title="Intensity",
        template="plotly_dark",
        plot_bgcolor='#0E1117', # Match default Streamlit Dark
        paper_bgcolor='#0E1117',
        hovermode="closest",
        dragmode="zoom",
        font=dict(
            family="sans-serif",
            size=12,
            color="white"
        ),
        xaxis=dict(
            gridcolor='#333333',
            showgrid=True,
            zerolinecolor='#333333'
        ),
        yaxis=dict(
            gridcolor='#333333',
            showgrid=True,
            zerolinecolor='#666666', # Stronger zeroline for mirror plot
            zerolinewidth=2
        )
    )
    
    return fig


def plot_mass_error(json_markers, marker_db, error_mode='ppm'):
    """
    Creates a Mass vs Error scatter plot using Plotly Express.
    Includes a marginal histogram to show error distribution.
    error_mode: 'ppm' or 'da'
    """
    if not json_markers or not marker_db:
        return go.Figure()

    plot_data = []
    
    for m in json_markers:
        label = m.get('l', '').strip()
        db_entry = marker_db.get(label)
        
        if db_entry:
            mz_obs = m['m']
            mz_theo = db_entry['mass']
            intensity = m.get('i', 100)
            gene = db_entry['gene']
            
            error = 0
            if error_mode == 'da':
                error = mz_obs - mz_theo
            else:
                error = ((mz_obs - mz_theo) / mz_theo) * 1e6
            
            plot_data.append({
                'mz': mz_obs,
                'error': error,
                'intensity': intensity,
                'gene': gene,
                'label': label
            })
    
    if not plot_data:
        return go.Figure()
        
    df_plot = pd.DataFrame(plot_data)
    
    # Use Plotly Express for the scatter with marginal distribution
    # This replicates the "Seaborn jointplot" feel with interactive capabilities
    import plotly.express as px
    
    y_label = "Error (ppm)" if error_mode == 'ppm' else "Error (Da)"
    
    fig = px.scatter(
        df_plot,
        x='mz',
        y='error',
        color='gene',
        size='intensity',
        hover_data=['label', 'intensity'],
        marginal_y="histogram", # The key "Seaborn-replacement" feature
        title=f"Mass Accuracy ({'PPM' if error_mode == 'ppm' else 'Da'})",
        template="plotly_dark"
    )
    
    # Custom styling to match app theme
    fig.update_layout(
        plot_bgcolor='#0E1117',
        paper_bgcolor='#0E1117',
        font=dict(color="white"),
        xaxis=dict(
            title="Observed Mass (m/z)",
            gridcolor='#333333',
            showgrid=True
        ),
        yaxis=dict(
            title=y_label,
            gridcolor='#333333',
            showgrid=True,
            zeroline=True,
            zerolinecolor='white', 
            zerolinewidth=1
        ),
        height=500 # Slightly taller to accommodate partial marginal
    )
    
    return fig
