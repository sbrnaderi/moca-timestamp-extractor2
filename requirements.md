# Requirements: Audio Timestamp Extractor

## 1. Overview

A web-based tool for manually marking and extracting timestamps from audio recordings. The application enables researchers to mark six timestamps per audio file (end of avatar voice and beginning of five words: "Face", "Velvet", "Church", "Daisy", "Red") and export the data for analysis.

## 2. Functional Requirements

### 2.1 Audio File Input

| ID | Requirement |
|----|-------------|
| FR-2 | The system shall support loading WAV files from a specified folder path |

### 2.2 Audio Navigation

| ID | Requirement |
|----|-------------|
| FR-4 | The system shall provide Previous/Next navigation buttons to move between audio files |
| FR-5 | The system shall provide a dropdown selector to jump directly to any loaded file |
| FR-6 | The system shall provide an audio player with waveform visualization to listen to the current file |

### 2.3 Timestamp Marking

| ID | Requirement |
|----|-------------|
| FR-7 | The system shall allow marking six timestamps per audio file: End of avatar voice, and beginning of five words ("Face", "Velvet", "Church", "Daisy", "Red") |
| FR-8 | The system shall provide six slider controls with millisecond precision (0.001s) for timestamp adjustment |
| FR-9 | The system shall display an interactive waveform visualization of the audio |
| FR-10 | The system shall overlay vertical markers on the waveform indicating all six timestamp positions (red=avatar end, green=Word1, blue=Word2, orange=Word3, purple=Word4, yellow=Word5) |

### 2.4 Data Persistence

| ID | Requirement |
|----|-------------|
| FR-12 | The system shall save six timestamps per audio file to a JSON cache file (`timestamp_cache.json`) |
| FR-13 | The system shall allow only ONE timestamp set (6 values) per audio file |
| FR-14 | The system shall overwrite previously saved timestamps when a new pair is saved for the same file |
| FR-15 | When loading timestamps for an audio file, the system shall use the following priority order: (1) Load from JSON cache file if present, (2) Initialize sliders to 0.0 |
| FR-16 | ~~The system shall use a hardcoded CSV file (`naming_all_reaction_times_mctor.csv`) containing pre-existing timestamps as a fallback data source~~ (REMOVED) |
| FR-17 | The system shall automatically populate the sliders with saved timestamp values when switching to a file |
| FR-17.1 | When switching files via the dropdown selector, the system shall reset and reload timestamp values from cache or CSV (matching the behavior of Previous/Next navigation buttons) |
| FR-18 | The system shall display the count of files with cached timestamp pairs in the sidebar |
| FR-19 | When the user clicks the "Save this timestamp pair" button, the system shall save the current timestamps AND automatically navigate to the next audio file (if there is one) |
| FR-20 | On page load or reload, the system shall automatically skip all files that already have cached timestamps and load the first file that does NOT have timestamps in the cache |
| FR-21 | The system shall display a progress bar at the top of the page showing the percentage of files that have been completed (have cached timestamps) |
| FR-22 | The progress bar shall display the percentage in a caption AND show a count of completed files vs total files in a metric (e.g., caption: "45.0% of files have been timestamped", metric: "50/110") |

### 2.5 Export

| ID | Requirement |
|----|-------------|
| FR-23 | The system shall export all saved timestamps to CSV format |
| FR-24 | The CSV export shall include: File name, Avatar End timestamp, Word1 Start, Word2 Start, Word3 Start, Word4 Start, Word5 Start, and Participant ID |

### 2.6 Authentication

| ID | Requirement |
|----|-------------|
| FR-25 | The system shall require user authentication before accessing the main application |
| FR-26 | The system shall provide a login page with username and password fields |
| FR-27 | The system shall validate credentials against a predefined username and password |
| FR-28 | The system shall maintain authentication state across the session |
| FR-29 | The system shall display the main application only after successful authentication |

## 3. Non-Functional Requirements

| ID | Requirement |
|----|-------------|
| NFR-1 | The system shall be implemented as a Streamlit web application |
| NFR-2 | The system shall support only WAV audio file format |
| NFR-3 | The system shall visualize waveforms using downsampling for performance with long audio files (static Plotly visualization) |
| NFR-4 | The system shall provide an interactive waveform visualization in the audio player using the Audix (streamlit-advanced-audio) component |
| NFR-5 | The system shall maintain session state across file navigation |
| NFR-6 | The system shall use session state management for authentication |
| NFR-7 | The authentication system shall be simple session-based login without external dependencies |

## 4. User Interface Layout

```
┌─────────────────────────────────────────────────────────────┐
│  Sidebar                    │  Main Content Area            │
│  ─────────────────────────  │  ───────────────────────────  │
│  - File Uploader            │  - File Info (duration, SR)   │
│  - Folder Path Input        │  - Waveform Visualization     │
│  - File Navigation          │  - Timestamp Sliders (x6)     │
│  - Cache Info               │  - Save Button                │
│  - Cache Management         │  - Audio Player               │
│                            │  - Export Section             │
└─────────────────────────────────────────────────────────────┘
```

## 5. Data Structures

### Cache File Format (`timestamp_cache.json`)
```json
{
  "filename1.wav": [avatar_end_timestamp, word1_timestamp, word2_timestamp, word3_timestamp, word4_timestamp, word5_timestamp],
  "filename2.wav": [avatar_end_timestamp, word1_timestamp, word2_timestamp, word3_timestamp, word4_timestamp, word5_timestamp]
}
```

### CSV Export Format
| File | Avatar_End | Word1_Start | Word2_Start | Word3_Start | Word4_Start | Word5_Start | Participant_ID |
|------|------------|-------------|-------------|-------------|-------------|-------------|---------------|
| filename1.wav | 1.234 | 1.456 | 1.678 | 1.890 | 2.102 | 2.314 | TR1 |
