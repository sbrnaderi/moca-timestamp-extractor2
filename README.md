# Audio Timestamp Extractor

A simple Streamlit app for extracting timestamps from audio files using sliders.

## Features

- Load WAV files from upload or folder
- Visualize audio waveform with Plotly chart
- Mark two events per timestamp pair using sliders:
  - **Event 1**: End of word (red marker)
  - **Event 2**: Beginning of word (green marker)
- Save timestamp pairs with one click
- View all saved pairs for each file
- Audio playback
- Navigation between multiple files
- Export all timestamps to CSV with calculated durations

## Setup

```bash
# Create virtual environment
uv venv

# Install dependencies
uv pip install streamlit librosa plotly numpy scipy soundfile

# Run the app
uv run streamlit run app.py
```

## Usage

1. Open the app in your browser (usually at `http://localhost:8501`)
2. Either:
   - Upload WAV files using the file uploader in the sidebar
   - Enter a folder path containing WAV files
3. Navigate between files using the Previous/Next buttons or the dropdown
4. Use the sliders to mark timestamps:
   - Adjust **Event 1** slider to mark the end of a word (red vertical line)
   - Adjust **Event 2** slider to mark the beginning of the next word (green vertical line)
   - Click **"Save this timestamp pair"** to store the pair
   - Click **"Clear current timestamps"** to reset the sliders
5. View all saved timestamp pairs listed below the waveform with calculated durations
6. Export all collected timestamps to CSV using the export button

## App Structure

- `app.py` - Main Streamlit application
- Virtual environment in `.venv/`
