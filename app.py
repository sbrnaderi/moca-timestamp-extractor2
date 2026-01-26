import streamlit as st
import librosa
import numpy as np
import json
import pandas as pd
import re
from pathlib import Path
from streamlit_advanced_audio import audix, WaveSurferOptions, CustomizedRegion


st.set_page_config(page_title="Audio Timestamp Extractor", layout="wide")

st.markdown("""
<style>
/* Make selectbox dropdown scrollable */
div[data-baseweb="select"] > div {
    max-height: 300px;
    overflow-y: auto;
}
</style>
""", unsafe_allow_html=True)

# Constants
TIMESTAMP_OFFSET = 4.17  # Seconds to subtract from CSV timestamps
CACHE_FILE = Path("timestamp_cache.json")
CSV_FILE = Path("naming_all_reaction_times_mctor.csv")
CREDENTIALS_FILE = Path("credentials.json")


def load_timestamps_from_cache():
    """Load timestamps from cache file if it exists.

    Handles legacy format where values were lists of pairs by using only the last pair.
    New format: {"file.wav": [event1, event2]}
    Legacy format: {"file.wav": [[t1_1, t2_1], [t1_2, t2_2], ...]}
    """
    if CACHE_FILE.exists():
        try:
            with open(CACHE_FILE, 'r') as f:
                data = json.load(f)

            converted_data = {}

            for filename, value in data.items():
                if isinstance(value, list):
                    if len(value) == 0:
                        continue  # Skip empty lists
                    elif len(value) == 2 and all(isinstance(x, (int, float)) for x in value):
                        # New format: [event1, event2]
                        converted_data[filename] = value
                    elif len(value) > 0 and isinstance(value[0], list):
                        # Legacy format: [[t1_1, t2_1], [t1_2, t2_2], ...]
                        # Take only the last pair
                        converted_data[filename] = value[-1]
                    else:
                        continue  # Unknown format, skip
                elif isinstance(value, tuple):
                    # Already a tuple (new format)
                    converted_data[filename] = list(value)
                else:
                    continue  # Single value or other format, skip

            return converted_data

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


def parse_filename(file_name):
    """Extract participant ID, trial number, and animal from filename.

    Format: {ParticipantId} - {description}-naming-{trial_number}.{extension}
    Example: TR1 - Recording-naming-1.wav -> ParticipantId: "TR1", Trial: 1, Animal: "lion"

    Returns:
        Tuple (participant_id, trial_number, animal) or (None, None, None) if parsing fails
    """
    # Extract participant ID (e.g., "TR1", "TR2")
    participant_match = re.match(r'^([A-Za-z]+\d+)', file_name)
    if not participant_match:
        return (None, None, None)

    participant_id = participant_match.group(1)

    # Extract trial number from naming-N pattern
    trial_match = re.search(r'-naming-(\d+)', file_name)
    if not trial_match:
        return (None, None, None)

    trial_number = int(trial_match.group(1))

    # Map trial number to animal
    animal_map = {
        1: 'lion',
        2: 'rhino',
        3: 'camel'
    }

    animal = animal_map.get(trial_number)

    return (participant_id, trial_number, animal)


def load_csv_data():
    """Load CSV data into session state.

    Returns:
        Dictionary mapping lowercase participant IDs to data rows
    """
    if not CSV_FILE.exists():
        return {}

    try:
        df = pd.read_csv(CSV_FILE)
        csv_data = {}

        for _, row in df.iterrows():
            participant_id = str(row['ParticipantId']).lower()
            csv_data[participant_id] = row

        return csv_data

    except Exception as e:
        st.warning(f"Could not load CSV: {e}")
        return {}


# Initialize session state for authentication
if 'authenticated' not in st.session_state:
    st.session_state.authenticated = False

def load_credentials():
    """Load credentials from JSON file"""
    if CREDENTIALS_FILE.exists():
        try:
            with open(CREDENTIALS_FILE, 'r') as f:
                creds = json.load(f)
                return creds.get('username', 'admin'), creds.get('password', 'admin123')
        except Exception as e:
            st.warning(f"Could not load credentials file, using defaults: {e}")
            return 'admin', 'admin123'
    return 'admin', 'admin123'

# Simple login function
def show_login_page():
    st.title("🔐 Audio Timestamp Extractor - Login")
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("---")
        username = st.text_input("Username", placeholder="Enter your username")
        password = st.text_input("Password", type="password", placeholder="Enter your password")
        
        if st.button("Login", use_container_width=True):
            valid_username, valid_password = load_credentials()
            if username == valid_username and password == valid_password:
                st.session_state.authenticated = True
                st.success("Login successful!")
                st.rerun()
            else:
                st.error("Invalid username or password")

# Initialize session state
if 'current_file_idx' not in st.session_state:
    st.session_state.current_file_idx = 0
if 'timestamps' not in st.session_state:
    st.session_state.timestamps = load_timestamps_from_cache()
if 'csv_data' not in st.session_state:
    st.session_state.csv_data = load_csv_data()
if 'current_event1' not in st.session_state:
    st.session_state.current_event1 = None
if 'current_event2' not in st.session_state:
    st.session_state.current_event2 = None
if '_initial_skip_done' not in st.session_state:
    st.session_state._initial_skip_done = False


def get_current_values(display_name):
    """Get current timestamp values for a file using three-tier fallback system.

    Priority:
    1. JSON cache (highest priority)
    2. CSV data (with TIMESTAMP_OFFSET applied)
    3. Default zeros (lowest priority)

    Args:
        display_name: Audio filename

    Returns:
        Tuple of two floats (event1_timestamp, event2_timestamp)
    """
    # Priority 1: Check JSON cache
    cache_data = st.session_state.timestamps
    if display_name in cache_data:
        cached_value = cache_data[display_name]
        if cached_value and len(cached_value) == 2:
            return (float(cached_value[0]), float(cached_value[1]))

    # Priority 2: Check CSV data
    participant_id, trial_number, animal = parse_filename(display_name)
    if participant_id is not None and animal is not None:
        csv_key = participant_id.lower()
        if csv_key in st.session_state.csv_data:
            row = st.session_state.csv_data[csv_key]
            event1_col = f'end_of_avatar_voice_{animal}'
            event2_col = f'start_of_word_{animal}'

            event1_val = row.get(event1_col, 0.0)
            event2_val = row.get(event2_col, 0.0)

            # Handle NaN values
            if pd.isna(event1_val):
                event1_val = 0.0
            if pd.isna(event2_val):
                event2_val = 0.0

            return (float(event1_val) - TIMESTAMP_OFFSET, float(event2_val) - TIMESTAMP_OFFSET)
        else:
            st.warning(f"Participant {participant_id} not found in CSV data")

    # Priority 3: Default to zeros
    return (0.0, 0.0)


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
    
    # Logout button in sidebar
    st.sidebar.divider()
    if st.sidebar.button("🚪 Logout"):
        st.session_state.authenticated = False
        st.rerun()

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
        st.sidebar.info(f"💾 Cached: {len(st.session_state.timestamps)} files")
    else:
        st.sidebar.info("No cache file")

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

    # Calculate and display progress
    total_files = len(audio_files)
    cached_count = sum(1 for f in audio_files if f.name in st.session_state.timestamps)
    progress_percentage = (cached_count / total_files) * 100 if total_files > 0 else 0

    # Display progress bar at the top
    st.subheader("Progress")
    col1, col2 = st.columns([3, 1])
    with col1:
        st.progress(progress_percentage / 100)
    with col2:
        st.metric("Complete", f"{cached_count}/{total_files}")
    st.caption(f"{progress_percentage:.1f}% of files have been timestamped")

    # File navigation
    file_names = [f.name for f in audio_files]

    # Automatically skip to first uncached file on initial load
    if not st.session_state._initial_skip_done:
        for idx, file_obj in enumerate(audio_files):
            display_name = file_obj.name
            if display_name not in st.session_state.timestamps:
                # Found first uncached file
                st.session_state.current_file_idx = idx
                break
        st.session_state._initial_skip_done = True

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
            label_visibility="collapsed",
            on_change=lambda: st.session_state.update(current_event1=None, current_event2=None)
        )

    with col3:
        if st.button("Next →") and st.session_state.current_file_idx < len(audio_files) - 1:
            st.session_state.current_file_idx += 1
            st.session_state.current_event1 = None
            st.session_state.current_event2 = None
            st.rerun()

    # Load current audio
    current_file = audio_files[st.session_state.current_file_idx]

    # Clean up old temp file from Audix player if it exists and current file is different
    if 'temp_audio_file' in st.session_state:
        import os
        if os.path.exists(st.session_state.temp_audio_file):
            os.unlink(st.session_state.temp_audio_file)
        del st.session_state.temp_audio_file

    # Handle both UploadedFile and Path objects
    if hasattr(current_file, 'getvalue'):
        # It's an UploadedFile - create temp file for both librosa and Audix
        import tempfile
        with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as tmp:
            tmp.write(current_file.getvalue())
            tmp_path = tmp.name

        # Store in session state for Audix to use later
        st.session_state.temp_audio_file = tmp_path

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

    # Timestamp input section
    st.subheader("Mark Timestamps")

    # Initialize using three-tier fallback system
    if st.session_state.current_event1 is None or st.session_state.current_event2 is None:
        event1_val, event2_val = get_current_values(display_name)
        st.session_state.current_event1 = event1_val
        st.session_state.current_event2 = event2_val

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
    if st.button("💾 Save this timestamp pair"):
        # Overwrite with new single pair format
        st.session_state.timestamps[display_name] = [
            st.session_state.current_event1,
            st.session_state.current_event2
        ]
        save_timestamps_to_cache(st.session_state.timestamps)

        # Navigate to next file if available
        if st.session_state.current_file_idx < len(audio_files) - 1:
            st.session_state.current_file_idx += 1
            st.session_state.current_event1 = None
            st.session_state.current_event2 = None
            st.rerun()

    # Audio player with timestamp markers
    st.subheader("Audio Player with Timestamp Markers")

    # Create custom regions for timestamp markers
    custom_regions = []
    if st.session_state.current_event1 is not None:
        custom_regions.append(
            CustomizedRegion(
                start=st.session_state.current_event1,
                end=st.session_state.current_event1 + 0.01,
                color="rgba(255, 0, 0, 0.5)"
            )
        )
    if st.session_state.current_event2 is not None:
        custom_regions.append(
            CustomizedRegion(
                start=st.session_state.current_event2,
                end=st.session_state.current_event2 + 0.01,
                color="rgba(0, 128, 0, 0.5)"
            )
        )

    # Configure Audix player with custom styling
    options = WaveSurferOptions(
        wave_color="#2B88D9",
        progress_color="#b91d47",
        cursor_color="#ff6b6b",
        height=120,
        bar_width=2,
        bar_gap=3,
        cursor_width=2
    )

    # Handle both UploadedFile and Path for audio player
    if hasattr(current_file, 'getvalue'):
        # It's an UploadedFile - use the temp file already created
        if 'temp_audio_file' in st.session_state:
            audix(
                st.session_state.temp_audio_file,
                wavesurfer_options=options,
                customized_regions=custom_regions
            )
    else:
        # It's a Path object
        audix(
            str(current_file),
            wavesurfer_options=options,
            customized_regions=custom_regions
        )

    # Show saved timestamp for current file
    if display_name in st.session_state.timestamps and st.session_state.timestamps[display_name]:
        st.subheader(f"Saved Timestamp for {display_name}")
        t1, t2 = st.session_state.timestamps[display_name]
        st.write(f"**Event 1** = {t1:.3f}s | **Event 2** = {t2:.3f}s | **Duration** = {t2 - t1:.3f}s")

    # Export section
    if st.session_state.timestamps:
        st.subheader("Export Data")
        if st.button("📥 Export all timestamps to CSV"):
            import csv
            from io import StringIO

            output = StringIO()
            writer = csv.writer(output)
            writer.writerow(['File', 'Event_1_End', 'Event_2_Begin', 'Duration', 'Participant_ID'])

            for filename, timestamps in st.session_state.timestamps.items():
                t1, t2 = timestamps
                participant_id, _, _ = parse_filename(filename)
                writer.writerow([filename, f"{t1:.3f}", f"{t2:.3f}", f"{t2 - t1:.3f}", participant_id if participant_id else ''])

            csv_data = output.getvalue()
            st.download_button(
                label="Download CSV",
                data=csv_data,
                file_name="timestamps.csv",
                mime="text/csv"
            )


if __name__ == "__main__":
    if not st.session_state.authenticated:
        show_login_page()
    else:
        main()
