# Audio Timestamp Extractor

A web-based tool for manually marking and extracting timestamps from audio recordings. The application enables researchers to mark two events per audio file (end of a word and beginning of a word) and export the data for analysis.

## Features

- **Authentication**: Secure login with username/password (read from `credentials.json`)
- **Audio File Input**: Load WAV files via upload or from a specified folder path
- **Audio Navigation**: Previous/Next buttons and dropdown selector to jump between files
- **Interactive Waveform**: Visualize audio with custom regions for timestamp markers
- **Timestamp Marking**: 
  - Event 1 (red): End of word
  - Event 2 (green): Beginning of word
  - Millisecond precision slider (0.001s)
- **Data Persistence**: Automatic caching to `timestamp_cache.json` with CSV fallback
- **Progress Tracking**: Visual progress bar showing completion percentage
- **Export**: Download all timestamps to CSV with file name, timestamps, duration, and participant ID

## Setup

```bash
# Install dependencies
pip install -r requirements.txt

# Create credentials file (credentials.json)
echo '{"username":"admin","password":"admin123"}' > credentials.json

# Run the app locally
streamlit run app.py
```

## Deployment to Streamlit Cloud

1. Push your code to GitHub
2. Ensure `credentials.json` is added to `.gitignore` (already done)
3. Create a `credentials.json` file in your app's working directory on Streamlit Cloud (via the Secrets section in your app settings)
4. Go to [share.streamlit.io](https://share.streamlit.io)
5. Click "New app" and connect your GitHub repository
6. Set main file to `app.py` and deploy

## Usage

1. Login with your credentials (default: `admin` / `admin123`)
2. Load audio files:
   - Upload WAV files via sidebar uploader
   - Enter folder path containing WAV files
3. Navigate between files using Previous/Next buttons or dropdown
4. Mark timestamps using sliders:
   - Adjust Event 1 slider (end of word, red marker)
   - Adjust Event 2 slider (beginning of word, green marker)
   - Click "Save this timestamp pair" (automatically navigates to next file)
5. Monitor progress using the progress bar at the top
6. Export all timestamps to CSV when complete

## Data Files

- `timestamp_cache.json`: Stores saved timestamp pairs (format: `{"filename.wav": [event1, event2]}`)
- `naming_all_reaction_times_mctor.csv`: Fallback data source with pre-existing timestamps
- `credentials.json`: Authentication credentials (gitignored for security)

## Requirements

See `requirements.md` for detailed functional and non-functional requirements.

## App Structure

- `app.py` - Main Streamlit application
- `requirements.md` - Detailed requirements specification
- `requirements.txt` - Python dependencies
- `.gitignore` - Git ignore rules (excludes credentials and data files)
