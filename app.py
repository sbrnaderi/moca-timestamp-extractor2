import streamlit as st
import librosa
import plotly.graph_objects as go
import numpy as np
import json
from pathlib import Path


st.set_page_config(page_title="Audio Timestamp Extractor", layout="wide")

# Cache file path
CACHE_FILE = Path("timestamp_cache.json")


def load_timestamps_from_cache():
    """Load timestamps from cache file if it exists"""
    if CACHE_FILE.exists():
        try:
            with open(CACHE_FILE, 'r') as f:
                return json.load(f)
        except Exception as e:
            st.warning(f"Could not load cache: {e}")
            return {}
    return {}


def save_timestamps_to_cache(timestamps):
    """Save timestamps to cache file"""
    try:
        with open(CACHE_FILE, 'w') as f:
            json.dump(timestamps, f, indent=2)
    except Exception as e:
        st.error(f"Could not save cache: {e}")


# Initialize session state
if 'current_file_idx' not in st.session_state:
    st.session_state.current_file_idx = 0
if 'timestamps' not in st.session_state:
    st.session_state.timestamps = load_timestamps_from_cache()
if 'current_event1' not in st.session_state:
    st.session_state.current_event1 = None
if 'current_event2' not in st.session_state:
    st.session_state.current_event2 = None


def load_audio(file_path):
    """Load audio file and return waveform data"""
    try:
        y, sr = librosa.load(file_path, sr=None)
        return y, sr
    except Exception as e:
        st.error(f"Error loading audio: {e}")
        return None, None


def main():
    st.title("Audio Timestamp Extractor")
    st.caption("Use the slider or text input to mark timestamps for two events")

    # Sidebar for file selection
    st.sidebar.header("Audio Files")

    # Option 1: Upload files
    uploaded_files = st.sidebar.file_uploader(
        "Upload WAV files",
        type=['wav'],
        accept_multiple_files=True
    )

    # Option 2: Select folder
    folder_path = st.sidebar.text_input("Or enter folder path:", "./audio_files")

    # Cache management
    st.sidebar.divider()
    st.sidebar.subheader("Cache")
    if CACHE_FILE.exists():
        total_pairs = sum(len(pairs) for pairs in st.session_state.timestamps.values())
        st.sidebar.info(f"💾 Cached: {total_pairs} pairs in {len(st.session_state.timestamps)} files")
    else:
        st.sidebar.info("No cache file")
    if st.sidebar.button("🗑️ Clear cache file"):
        if CACHE_FILE.exists():
            CACHE_FILE.unlink()
            st.session_state.timestamps = {}
            st.sidebar.success("Cache cleared!")
            st.rerun()
        else:
            st.sidebar.info("No cache file found")

    # Get list of audio files
    audio_files = []

    if uploaded_files:
        audio_files = list(uploaded_files)
    elif folder_path:
        folder = Path(folder_path)
        if folder.exists() and folder.is_dir():
            audio_files = sorted(folder.glob("*.wav"))
            if not audio_files:
                st.sidebar.warning(f"No WAV files found in {folder_path}")

    if not audio_files:
        st.info("👆 Upload some WAV files or enter a folder path to get started")
        return

    # File navigation
    file_names = [f.name for f in audio_files]

    col1, col2, col3 = st.sidebar.columns([1, 2, 1])
    with col1:
        if st.button("← Prev") and st.session_state.current_file_idx > 0:
            st.session_state.current_file_idx -= 1
            st.session_state.current_event1 = None
            st.session_state.current_event2 = None
            st.rerun()

    with col2:
        st.session_state.current_file_idx = st.selectbox(
            "Select file",
            range(len(file_names)),
            index=st.session_state.current_file_idx,
            format_func=lambda i: file_names[i],
            label_visibility="collapsed"
        )

    with col3:
        if st.button("Next →") and st.session_state.current_file_idx < len(audio_files) - 1:
            st.session_state.current_file_idx += 1
            st.session_state.current_event1 = None
            st.session_state.current_event2 = None
            st.rerun()

    # Load current audio
    current_file = audio_files[st.session_state.current_file_idx]

    # Handle both UploadedFile and Path objects
    if hasattr(current_file, 'getvalue'):
        # It's an UploadedFile
        import tempfile
        with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as tmp:
            tmp.write(current_file.getvalue())
            tmp_path = tmp.name
        y, sr = load_audio(tmp_path)
        display_name = current_file.name
    else:
        # It's a Path object
        y, sr = load_audio(current_file)
        display_name = current_file.name

    if y is None:
        return

    duration = len(y) / sr

    # Display current file info
    st.subheader(f"📄 {display_name}")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Duration", f"{duration:.2f} seconds")
    with col2:
        st.metric("Sample Rate", f"{sr} Hz")
    with col3:
        st.metric("Samples", f"{len(y):,}")

    # Create time array (downsample for plotting performance)
    plot_samples = min(len(y), 10000)
    step = max(1, len(y) // plot_samples)
    time_array = np.linspace(0, duration, plot_samples)
    y_downsampled = y[::step][:plot_samples]

    # Timestamp input section
    st.subheader("Mark Timestamps")

    # Initialize if None
    if st.session_state.current_event1 is None:
        st.session_state.current_event1 = 0.0
    if st.session_state.current_event2 is None:
        st.session_state.current_event2 = 0.0

    col1, col2 = st.columns(2)

    with col1:
        st.write("**Event 1: End of word**")
        event1_slider = st.slider(
            "Timestamp (seconds)",
            min_value=0.0,
            max_value=duration,
            value=float(st.session_state.current_event1),
            step=0.001,
            format="%.3f s",
            key=f"event1_{st.session_state.current_file_idx}"
        )
        st.session_state.current_event1 = float(event1_slider)

    with col2:
        st.write("**Event 2: Beginning of word**")
        event2_slider = st.slider(
            "Timestamp (seconds)",
            min_value=0.0,
            max_value=duration,
            value=float(st.session_state.current_event2),
            step=0.001,
            format="%.3f s",
            key=f"event2_{st.session_state.current_file_idx}"
        )
        st.session_state.current_event2 = float(event2_slider)

    # Add/Save pair button
    col1, col2, col3 = st.columns([1, 1, 2])
    with col1:
        if st.button("💾 Save this timestamp pair"):
            if display_name not in st.session_state.timestamps:
                st.session_state.timestamps[display_name] = []

            st.session_state.timestamps[display_name].append((
                st.session_state.current_event1,
                st.session_state.current_event2
            ))
            save_timestamps_to_cache(st.session_state.timestamps)
            st.success(f"Saved: Event 1 = {st.session_state.current_event1:.3f}s, Event 2 = {st.session_state.current_event2:.3f}s")

    with col2:
        if st.button("🗑️ Clear current timestamps"):
            st.session_state.current_event1 = None
            st.session_state.current_event2 = None
            st.rerun()

    # Create waveform plot with markers
    fig = go.Figure()

    # Add waveform trace
    fig.add_trace(go.Scatter(
        x=time_array,
        y=y_downsampled,
        mode='lines',
        name='Waveform',
        line=dict(color='#1f77b4', width=1),
        hovertemplate='Time: %{x:.3f}s<br>Amplitude: %{y:.3f}<extra></extra>'
    ))

    # Add vertical line for Event 1
    if st.session_state.current_event1 is not None:
        fig.add_vline(
            x=float(st.session_state.current_event1),
            line_dash="dash",
            line_color="red",
            line_width=2,
            annotation_text="Event 1",
            annotation_position="top"
        )

    # Add vertical line for Event 2
    if st.session_state.current_event2 is not None:
        fig.add_vline(
            x=float(st.session_state.current_event2),
            line_dash="dash",
            line_color="green",
            line_width=2,
            annotation_text="Event 2",
            annotation_position="top"
        )

    fig.update_layout(
        title="Audio Waveform with Timestamp Markers",
        xaxis_title="Time (seconds)",
        yaxis_title="Amplitude",
        hovermode='closest',
        height=400,
        margin=dict(l=0, r=0, t=40, b=0),
        showlegend=False
    )

    # Display plot (no event handling needed)
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})

    # Audio player
    st.subheader("Audio Player")

    # Handle both UploadedFile and Path for audio player
    if hasattr(current_file, 'getvalue'):
        st.audio(current_file.getvalue(), format='audio/wav')
    else:
        st.audio(str(current_file), format='audio/wav')

    # Show all saved timestamp pairs for current file
    if display_name in st.session_state.timestamps and st.session_state.timestamps[display_name]:
        st.subheader(f"Saved Timestamp Pairs for {display_name}")
        for i, (t1, t2) in enumerate(st.session_state.timestamps[display_name], 1):
            st.write(f"**Pair {i}:** Event 1 = {t1:.3f}s | Event 2 = {t2:.3f}s | Duration = {t2 - t1:.3f}s")

    # Export section
    if st.session_state.timestamps:
        st.subheader("Export Data")
        if st.button("📥 Export all timestamps to CSV"):
            import csv
            from io import StringIO

            output = StringIO()
            writer = csv.writer(output)
            writer.writerow(['File', 'Pair', 'Event_1_End', 'Event_2_Begin', 'Duration'])

            for filename, pairs in st.session_state.timestamps.items():
                for i, (t1, t2) in enumerate(pairs, 1):
                    writer.writerow([filename, i, f"{t1:.3f}", f"{t2:.3f}", f"{t2 - t1:.3f}"])

            csv_data = output.getvalue()
            st.download_button(
                label="Download CSV",
                data=csv_data,
                file_name="timestamps.csv",
                mime="text/csv"
            )


if __name__ == "__main__":
    main()
