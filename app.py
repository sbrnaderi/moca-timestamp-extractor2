import streamlit as st
import librosa
import numpy as np
import json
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
CONFIG_FILE = Path("config.json")
CACHE_FILE = Path("timestamp_cache.json")
CREDENTIALS_FILE = Path("credentials.json")

# Load configuration
def load_config():
    """Load configuration from config.json"""
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, 'r') as f:
                return json.load(f)
        except Exception as e:
            st.warning(f"Could not load config: {e}")
            return {}
    return {}

config = load_config()
LANGUAGE = config.get("language", "en")
WORD_LIST = config.get("words", {}).get(LANGUAGE, ["Face", "Velvet", "Church", "Daisy", "Red"])
NUM_WORDS = len(WORD_LIST)


def load_timestamps_from_cache():
    """Load timestamps from cache file if it exists.

    Expected format: {"file.wav": [avatar_end, word1, word2, word3, word4, word5]}
    """
    if CACHE_FILE.exists():
        try:
            with open(CACHE_FILE, 'r') as f:
                data = json.load(f)

            converted_data = {}

            for filename, value in data.items():
                if isinstance(value, list) and len(value) == 6 and all(isinstance(x, (int, float)) for x in value):
                    converted_data[filename] = value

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
    """Extract participant ID from filename.

    Format: {ParticipantId} - {description}.{extension}
    Example: TR1 - Recording.wav -> ParticipantId: "TR1"

    Returns:
        String participant_id or empty string if parsing fails
    """
    # Extract participant ID (e.g., "TR1", "TR2")
    participant_match = re.match(r'^([A-Za-z]+\d+)', file_name)
    if not participant_match:
        return ""

    return participant_match.group(1)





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
if 'current_events' not in st.session_state:
    st.session_state.current_events = [None] * (NUM_WORDS + 1)  # [avatar_end, word1, word2, word3, word4, word5]
if '_initial_skip_done' not in st.session_state:
    st.session_state._initial_skip_done = False


def get_current_values(display_name):
    """Get current timestamp values for a file using two-tier fallback system.

    Priority:
    1. JSON cache (highest priority)
    2. Default zeros (lowest priority)

    Args:
        display_name: Audio filename

    Returns:
        List of 6 floats (avatar_end, word1, word2, word3, word4, word5)
    """
    # Priority 1: Check JSON cache
    cache_data = st.session_state.timestamps
    if display_name in cache_data:
        cached_value = cache_data[display_name]
        if cached_value and len(cached_value) == 6:
            return [float(v) for v in cached_value]

    # Priority 2: Default to zeros
    return [0.0] * 6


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
            st.session_state.current_events = [None] * (NUM_WORDS + 1)
            st.rerun()

    with col2:
        st.session_state.current_file_idx = st.selectbox(
            "Select file",
            range(len(file_names)),
            index=st.session_state.current_file_idx,
            format_func=lambda i: file_names[i],
            label_visibility="collapsed",
            on_change=lambda: st.session_state.update(current_events=[None] * (NUM_WORDS + 1))
        )

    with col3:
        if st.button("Next →") and st.session_state.current_file_idx < len(audio_files) - 1:
            st.session_state.current_file_idx += 1
            st.session_state.current_events = [None] * (NUM_WORDS + 1)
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

    # Initialize using two-tier fallback system
    if any(v is None for v in st.session_state.current_events):
        values = get_current_values(display_name)
        st.session_state.current_events = values

    # Define labels and colors for all 6 events
    event_labels = ["End of Avatar Voice"] + [f"Start of '{word}'" for word in WORD_LIST]
    label_colors = [
        "#FFFFFF",  # White - Avatar voice end
        "#90EE90",  # Light Green - Word 1
        "#6495ED",  # Light Blue - Word 2
        "#FFC864",  # Light Orange - Word 3
        "#AFEEEE",  # Light Cyan - Word 4
        "#FF6464"   # Light Red - Word 5
    ]

    # Use 3 columns to display all 6 sliders
    cols = st.columns(3)
    for i, label in enumerate(event_labels):
        col = cols[i % 3]
        with col:
            # Create colored indicator next to label
            color_hex = label_colors[i]
            st.markdown(f"**{label}** :<span style='display:inline-block; width:12px; height:12px; background-color:{color_hex}; border-radius:50%; margin-left:4px; vertical-align:middle;'></span>", unsafe_allow_html=True)
            current_val = st.session_state.current_events[i] if st.session_state.current_events[i] is not None else 0.0
            slider = st.slider(
                "Timestamp (seconds)",
                min_value=0.0,
                max_value=duration,
                value=float(current_val),
                step=0.001,
                format="%.3f s",
                key=f"event_{i}_{st.session_state.current_file_idx}"
            )
            st.session_state.current_events[i] = float(slider)

    # Save button
    if st.button("💾 Save all timestamps"):
        st.session_state.timestamps[display_name] = st.session_state.current_events.copy()
        save_timestamps_to_cache(st.session_state.timestamps)

        # Navigate to next file if available
        if st.session_state.current_file_idx < len(audio_files) - 1:
            st.session_state.current_file_idx += 1
            st.session_state.current_events = [None] * (NUM_WORDS + 1)
            st.rerun()

    # Audio player with timestamp markers
    st.subheader("Audio Player with Timestamp Markers")

    # Create custom regions for all 6 timestamp markers
    colors = [
        "rgba(255, 255, 255, 0.7)",  # White - Avatar voice end
        "rgba(144, 238, 144, 0.7)",  # Light Green - Word 1
        "rgba(100, 149, 237, 0.7)", # Light Blue - Word 2
        "rgba(255, 200, 100, 0.7)", # Light Orange - Word 3
        "rgba(175, 238, 238, 0.7)", # Light Cyan - Word 4
        "rgba(255, 100, 100, 0.7)"  # Light Red - Word 5 ("Red")
    ]

    custom_regions = []
    for i, event_time in enumerate(st.session_state.current_events):
        if event_time is not None:
            custom_regions.append(
                CustomizedRegion(
                    start=event_time,
                    end=event_time + 0.05,  # Thicker line (0.05s instead of 0.01s)
                    color=colors[i]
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
        st.subheader(f"Saved Timestamps for {display_name}")
        events = st.session_state.timestamps[display_name]
        for i, label in enumerate(event_labels):
            if events[i] is not None:
                color_hex = label_colors[i]
                st.markdown(f"**{label}** :<span style='display:inline-block; width:12px; height:12px; background-color:{color_hex}; border-radius:50%; margin-left:4px; vertical-align:middle;'></span>: {events[i]:.3f}s", unsafe_allow_html=True)
        # Show durations between consecutive events
        st.write("---")
        st.write("**Intervals:**")
        for i in range(len(events) - 1):
            if events[i] is not None and events[i+1] is not None:
                interval = events[i+1] - events[i]
                st.write(f"{event_labels[i]} → {event_labels[i+1]}: {interval:.3f}s")

    # Export section
    if st.session_state.timestamps:
        st.subheader("Export Data")
        if st.button("📥 Export all timestamps to CSV"):
            import csv
            from io import StringIO

            output = StringIO()
            writer = csv.writer(output)
            header = ['File', 'Avatar_End'] + [f'Word{i+1}_Start' for i in range(NUM_WORDS)] + ['Participant_ID']
            writer.writerow(header)

            for filename, timestamps in st.session_state.timestamps.items():
                participant_id = parse_filename(filename)
                row = [filename] + [f"{t:.3f}" for t in timestamps] + [participant_id if participant_id else '']
                writer.writerow(row)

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
