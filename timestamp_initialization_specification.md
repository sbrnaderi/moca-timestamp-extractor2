# Timestamp Initialization System - Technical Specification

## Overview

This document describes the three-tier fallback system used to initialize timestamp slider values for audio files. The system prioritizes user-saved values from a JSON cache, falls back to pre-existing data from a CSV file, and defaults to zeros when no data is available.

## System Architecture

### Data Sources (in priority order)

1. **JSON Cache File** (`timestamp_cache.json`) - Highest priority
2. **CSV Data File** (`naming_all_reaction_times_mctor.csv`) - Secondary priority
3. **Default Values** - Lowest priority (0.0, 0.0)

### Constants

```python
TIMESTAMP_OFFSET = 4.17  # Seconds to subtract from CSV timestamps
CACHE_FILE = Path("timestamp_cache.json")
CSV_FILE = Path("naming_all_reaction_times_mctor.csv")
```

## Data Format Specifications

### 1. JSON Cache File Format

**File Path:** `timestamp_cache.json`

**Structure:**
```json
{
  "filename1.wav": [event1_timestamp, event2_timestamp],
  "filename2.wav": [event1_timestamp, event2_timestamp]
}
```

**Example:**
```json
{
  "TR1 - Recording-naming-1.wav": [2.345, 3.456],
  "TR2 - Recording-naming-2.wav": [1.234, 2.567]
}
```

**Key Points:**
- Keys are audio filenames (with extension)
- Values are lists/tuples with exactly 2 numeric elements
- Element 0: Event 1 timestamp (end of word)
- Element 1: Event 2 timestamp (beginning of word)
- Timestamps are in seconds, can be floats
- Empty lists `[]` should be skipped/ignored

**Legacy Format Handling:**
The system should handle legacy formats where values were lists of pairs:
```json
{
  "filename.wav": [[t1_1, t2_1], [t1_2, t2_2], ...]
}
```
In this case, use only the **last pair** in the list.

### 2. CSV File Format

**File Path:** `naming_all_reaction_times_mctor.csv`

**Required Columns:**
- `ParticipantId` - Participant identifier (e.g., "TR1", "TR2")
- `end_of_avatar_voice_{animal}` - Event 1 timestamp for each animal
- `start_of_word_{animal}` - Event 2 timestamp for each animal

**Example Structure:**
| ParticipantId | end_of_avatar_voice_lion | start_of_word_lion | end_of_avatar_voice_rhino | start_of_word_rhino | end_of_avatar_voice_camel | start_of_word_camel |
|--------------|-------------------------|-------------------|--------------------------|-------------------|-------------------------|-------------------|
| TR1 | 6.517 | 7.687 | 8.234 | 9.123 | 10.456 | 11.789 |
| TR2 | 6.340 | 7.450 | 8.100 | 9.200 | 10.300 | 11.400 |

**Key Points:**
- ParticipantId should be case-insensitive (convert to lowercase for lookup)
- Animal values: lion, rhino, camel
- Timestamps are in seconds
- Missing values (NaN) should be treated as 0.0

### 3. Filename Parsing Pattern

**Format:** `{ParticipantId} - {description}-naming-{trial_number}.{extension}`

**Examples:**
- `TR1 - Recording-naming-1.wav` → ParticipantId: "TR1", Trial: 1, Animal: "lion"
- `TR2 - Session-naming-2.wav` → ParticipantId: "TR2", Trial: 2, Animal: "rhino"
- `TR3 - Test-naming-3.wav` → ParticipantId: "TR3", Trial: 3, Animal: "camel"

**Trial Number to Animal Mapping:**
- Trial 1 → "lion"
- Trial 2 → "rhino"
- Trial 3 → "camel"

**Regex Patterns:**
- Participant ID: `^([A-Za-z]+\d+)`
- Trial number: `-naming-(\d+)`

## Implementation Algorithm

### Main Function: `get_current_values(display_name)`

**Input:** Audio filename (e.g., "TR1 - Recording-naming-1.wav")

**Output:** Tuple of two floats (event1_timestamp, event2_timestamp)

**Pseudocode:**
```
function get_current_values(display_name):
    # Priority 1: Check JSON cache
    cache_data = load_timestamps_from_cache()
    if display_name in cache_data and cache_data[display_name] is not empty:
        return (float(cache_data[display_name][0]), float(cache_data[display_name][1]))

    # Priority 2: Check CSV data
    participant_id, trial_number, animal = parse_filename(display_name)
    if participant_id is not None and animal is not None and csv_data is loaded:
        csv_key = participant_id.lower()
        if csv_key in csv_data:
            row = csv_data[csv_key]
            event1_col = f'end_of_avatar_voice_{animal}'
            event2_col = f'start_of_word_{animal}'

            event1_val = row.get(event1_col, 0.0)
            event2_val = row.get(event2_col, 0.0)

            if event1_val is NaN: event1_val = 0.0
            if event2_val is NaN: event2_val = 0.0

            return (float(event1_val) - TIMESTAMP_OFFSET, float(event2_val) - TIMESTAMP_OFFSET)
        else:
            show_warning(f"Participant {participant_id} not found in CSV data")
            return (0.0, 0.0)

    # Priority 3: Default to zeros
    return (0.0, 0.0)
```

## Supporting Functions

### 1. `load_timestamps_from_cache()`

**Purpose:** Load and parse the JSON cache file

**Returns:** Dictionary mapping filenames to timestamp pairs

**Algorithm:**
```
function load_timestamps_from_cache():
    if CACHE_FILE does not exist:
        return {}

    try:
        with open(CACHE_FILE, 'r') as f:
            data = json.load(f)

        converted_data = {}

        for filename, value in data.items():
            if isinstance(value, list):
                if len(value) == 0:
                    continue  # Skip empty lists
                elif len(value) == 2 and all numeric:
                    # New format: [event1, event2]
                    converted_data[filename] = value
                elif isinstance(value[0], list):
                    # Legacy format: [[t1_1, t2_1], [t1_2, t2_2], ...]
                    # Take only the last pair
                    converted_data[filename] = value[-1]
                else:
                    continue  # Unknown format, skip
            elif isinstance(value, tuple):
                # Already a tuple (new format)
                converted_data[filename] = value
            else:
                continue  # Single value or other format, skip

        return converted_data

    except Exception as e:
        show_warning(f"Could not load cache: {e}")
        return {}
```

### 2. `parse_filename(file_name)`

**Purpose:** Extract participant ID, trial number, and animal from filename

**Returns:** Tuple (participant_id, trial_number, animal) or (None, None, None)

**Algorithm:**
```
function parse_filename(file_name):
    # Extract participant ID (e.g., "TR1", "TR2")
    participant_match = regex_match(r'^([A-Za-z]+\d+)', file_name)
    if not participant_match:
        return (None, None, None)

    participant_id = participant_match.group(1)

    # Extract trial number from naming-N pattern
    trial_match = regex_search(r'-naming-(\d+)', file_name)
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
```

### 3. `load_csv_data()`

**Purpose:** Load CSV data into session state

**Returns:** Dictionary mapping lowercase participant IDs to data rows

**Algorithm:**
```
function load_csv_data():
    if CSV_FILE does not exist:
        return {}

    try:
        df = pandas.read_csv(CSV_FILE)
        csv_data = {}

        for each row in df:
            participant_id = row['ParticipantId'].lower()
            csv_data[participant_id] = row

        save csv_data to session_state
        return csv_data

    except Exception as e:
        show_warning(f"Could not load CSV: {e}")
        return {}
```

### 4. `save_to_cache_file(display_name, event1, event2)`

**Purpose:** Write timestamp pair to JSON cache file

**Algorithm:**
```
function save_to_cache_file(display_name, event1, event2):
    cache_data = load_timestamps_from_cache()
    cache_data[display_name] = [event1, event2]

    with open(CACHE_FILE, 'w') as f:
        json.dump(cache_data, f, indent=2)
```

## Data Flow Example

### Scenario 1: First Time Loading a File

```
1. User loads "TR1 - Recording-naming-1.wav"
2. get_current_values() is called
3. Check cache: "TR1 - Recording-naming-1.wav" not in timestamp_cache.json
4. Parse filename: participant_id="TR1", trial_number=1, animal="lion"
5. Check CSV: Find "tr1" in CSV data
6. Get values from CSV:
   - end_of_avatar_voice_lion = 6.517
   - start_of_word_lion = 7.687
7. Apply offset: 6.517 - 4.17 = 2.347, 7.687 - 4.17 = 3.517
8. Initialize sliders: Event 1 = 2.347s, Event 2 = 3.517s
```

### Scenario 2: Previously Saved File

```
1. User loads "TR1 - Recording-naming-1.wav"
2. get_current_values() is called
3. Check cache: "TR1 - Recording-naming-1.wav" found in timestamp_cache.json
4. Cache value: [2.500, 3.600]
5. Initialize sliders: Event 1 = 2.500s, Event 2 = 3.600s
6. CSV is ignored (cache has priority)
```

### Scenario 3: Saving Modified Values

```
1. User adjusts sliders to Event 1 = 2.800s, Event 2 = 3.900s
2. User clicks "Save" button
3. save_to_cache_file() is called
4. Load existing cache data
5. Update cache: {"TR1 - Recording-naming-1.wav": [2.800, 3.900]}
6. Write to timestamp_cache.json
7. Next time this file loads, it will use 2.800 and 3.900
```

## Key Design Decisions

### Why This Priority Order?

1. **Cache First**: Preserves user's manual adjustments across sessions
2. **CSV Second**: Provides intelligent initial guesses based on pre-existing data
3. **Defaults Last**: Ensures the app works even with no external data

### Why TIMESTAMP_OFFSET?

The CSV timestamps appear to be from a different reference point (possibly video time or system time). Subtracting 4.17 seconds aligns them with the audio waveform timeline.

### Why JSON Cache Instead of CSV?

- JSON is easier to read/write for simple key-value pairs
- Allows incremental updates without rewriting entire CSV
- Separates user edits from source data
- Simpler to merge with future CSV updates

### Case-Insensitive Participant Lookup

The CSV ParticipantId is converted to lowercase (`participant_id.lower()`) to handle potential inconsistencies in data entry (e.g., "TR1", "tr1", "Tr1" all work).

## Error Handling

- Missing cache file → Return empty dict
- Corrupted cache file → Return empty dict, show warning
- Missing CSV file → Return empty dict, show warning
- Participant not in CSV → Show warning, default to zeros
- Invalid filename format → Return (None, None, None) from parse_filename
- NaN values in CSV → Treat as 0.0
- Empty cache entries → Skip during load

## Session State Management

The CSV data should be loaded once and stored in session state to avoid repeated file I/O:

```python
if 'csv_data' not in st.session_state:
    st.session_state.csv_data = load_csv_data()
```

## File Persistence

- **Cache File**: Written immediately on save operations
- **CSV File**: Read-only (never modified by the app)
- **Cache Location**: `timestamp_cache.json` in app directory
- **CSV Location**: `naming_all_reaction_times_mctor.csv` in app directory

## Testing Checklist

When implementing this system, verify:

- [ ] Cache values override CSV values
- [ ] CSV values are used when cache is empty
- [ ] Zeros are used when neither cache nor CSV has data
- [ ] TIMESTAMP_OFFSET is applied to CSV values only
- [ ] Case-insensitive participant lookup works
- [ ] Filename parsing correctly extracts participant, trial, animal
- [ ] Legacy cache format (list of pairs) uses last pair
- [ ] NaN values in CSV are treated as zeros
- [ ] Missing participants in CSV show warning
- [ ] Cache file is created on first save
- [ ] Cache file updates don't affect other entries
