# Audio Timestamp Extractor - Delayed Recall Extension Plan

## Overview
Extend the existing Audio Timestamp Extractor app to handle **5 words of interest** instead of 1. This means tracking **6 timestamps** per audio file:
1. End of avatar voice (unchanged)
2. Beginning of Word 1
3. Beginning of Word 2
4. Beginning of Word 3
5. Beginning of Word 4
6. Beginning of Word 5

## Fixed Word List
The 5 words of interest are fixed and the same for all trials:
- Word 1: **"Face"**
- Word 2: **"Velvet"**
- Word 3: **"Church"**
- Word 4: **"Daisy"**
- Word 5: **"Red"**

## Trial Structure Change
**Important:** The app now supports **only 1 trial** instead of 3. This means:

1. **Remove trial number logic** - No more trial 1/2/3 mapping to lion/rhino/camel
2. **Remove animal mapping** - No need for the `animal_map` dictionary
3. **Simplify CSV columns** - No more per-animal columns (e.g., `_lion`, `_rhino`, `_camel`)

### Simplified CSV Column Format:
```
end_of_avatar_voice, start_of_word1, start_of_word2, start_of_word3, start_of_word4, start_of_word5
```

Instead of:
```
end_of_avatar_voice_lion, start_of_word_lion
end_of_avatar_voice_rhino, start_of_word_rhino
end_of_avatar_voice_camel, start_of_word_camel
```

### Filename parsing changes:
- **Keep the `parse_filename()` function** - It's still needed for extracting participant ID for CSV export
- Modify the function to only extract participant ID (ignore trial number and animal)
- Audio files no longer need the `-naming-1`, `-naming-2`, `-naming-3` pattern

---

## Changes Required by File/Component

### 1. Constants Section
**File:** `app.py`
- Add constant for number of words:
  ```python
  NUM_WORDS = 5
  WORD_LIST = ["Face", "Velvet", "Church", "Daisy", "Red"]  # Fixed word list
  ```

### 2. Session State Variables
**File:** `app.py`
- Replace `current_event1` and `current_event2` with a list:
  ```python
  # Before:
  if 'current_event1' not in st.session_state:
      st.session_state.current_event1 = None
  if 'current_event2' not in st.session_state:
      st.session_state.current_event2 = None

  # After:
  if 'current_events' not in st.session_state:
      st.session_state.current_events = [None] * (NUM_WORDS + 1)  # [avatar_end, word1, word2, word3, word4, word5]
  ```

### 3. Cache Loading Function (`load_timestamps_from_cache`)
**File:** `app.py`
- Expect a list of 6 floats per file
- No backward compatibility needed - assume fresh cache with 6 values

### 4. Cache Saving Function (`save_timestamps_to_cache`)
**File:** `app.py`
- No changes needed - already saves lists

### 5. Remove CSV Fallback Code
**File:** `app.py`
- Remove `load_csv_data()` function (no longer needed)
- Remove `CSV_FILE` constant
- Remove `TIMESTAMP_OFFSET` constant (or set to 0)
- Remove `csv_data` from session state initialization
- Remove `load_csv_data()` call in session state setup

### 6. Get Current Values Function (`get_current_values`)
**File:** `app.py`
- **Remove CSV fallback entirely** - Since we're now doing 1 trial with fixed words, the old multi-trial CSV format doesn't apply
- Change return from tuple of 2 values to list of 6 values
- Simplified two-tier fallback:
  1. JSON cache (highest priority)
  2. Default zeros (lowest priority)
- Remove CSV-related code including `load_csv_data()` call and CSV column lookups

```python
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
```

### 6. UI - Timestamp Input Section
**File:** `app.py` (in `main()` function)

**Before:** Two columns with 2 sliders
```python
col1, col2 = st.columns(2)
with col1:
    # Event 1 slider
with col2:
    # Event 2 slider
```

**After:** Dynamic rendering of 6 sliders
```python
# Define labels for all 6 events
event_labels = ["End of Avatar Voice"] + [f"Start of '{word}'" for word in WORD_LIST]

# Use 2 or 3 columns to display all sliders
cols = st.columns(3)
for i, label in enumerate(event_labels):
    col = cols[i % 3]
    with col:
        st.write(f"**{label}**")
        slider = st.slider(
            "Timestamp (seconds)",
            min_value=0.0,
            max_value=duration,
            value=float(st.session_state.current_events[i]) if st.session_state.current_events[i] is not None else 0.0,
            step=0.001,
            format="%.3f s",
            key=f"event_{i}_{st.session_state.current_file_idx}"
        )
        st.session_state.current_events[i] = float(slider)
```

### 7. Audio Player - Custom Regions
**File:** `app.py` (in `main()` function)

**Before:**
```python
custom_regions = []
if st.session_state.current_event1 is not None:
    custom_regions.append(CustomizedRegion(start=..., color="rgba(255, 0, 0, 0.5)"))
if st.session_state.current_event2 is not None:
    custom_regions.append(CustomizedRegion(start=..., color="rgba(0, 128, 0, 0.5)"))
```

**After:**
```python
# Define colors: red for avatar end, different colors for each word
colors = [
    "rgba(255, 0, 0, 0.5)",      # Red - Avatar voice end
    "rgba(0, 128, 0, 0.5)",      # Green - Word 1
    "rgba(0, 0, 255, 0.5)",      # Blue - Word 2
    "rgba(255, 165, 0, 0.5)",    # Orange - Word 3
    "rgba(128, 0, 128, 0.5)",    # Purple - Word 4
    "rgba(255, 255, 0, 0.5)"     # Yellow - Word 5
]

custom_regions = []
for i, event_time in enumerate(st.session_state.current_events):
    if event_time is not None:
        custom_regions.append(
            CustomizedRegion(
                start=event_time,
                end=event_time + 0.01,
                color=colors[i]
            )
        )
```

### 8. Save Button
**File:** `app.py` (in `main()` function)

**Before:**
```python
st.session_state.timestamps[display_name] = [
    st.session_state.current_event1,
    st.session_state.current_event2
]
```

**After:**
```python
st.session_state.timestamps[display_name] = st.session_state.current_events.copy()
```

### 9. Display Saved Timestamp
**File:** `app.py` (in `main()` function)

**Before:**
```python
if display_name in st.session_state.timestamps:
    t1, t2 = st.session_state.timestamps[display_name]
    st.write(f"Event 1 = {t1:.3f}s | Event 2 = {t2:.3f}s | Duration = {t2 - t1:.3f}s")
```

**After:**
```python
if display_name in st.session_state.timestamps:
    st.subheader(f"Saved Timestamps for {display_name}")
    events = st.session_state.timestamps[display_name]
    for i, label in enumerate(event_labels):
        if events[i] is not None:
            st.write(f"**{label}**: {events[i]:.3f}s")
    # Show durations between consecutive events
    st.write("---")
    st.write("**Intervals:**")
    for i in range(len(events) - 1):
        if events[i] is not None and events[i+1] is not None:
            duration = events[i+1] - events[i]
            st.write(f"{event_labels[i]} → {event_labels[i+1]}: {duration:.3f}s")
```

### 10. Export to CSV
**File:** `app.py` (in `main()` function)

**Before:**
```python
writer.writerow(['File', 'Event_1_End', 'Event_2_Begin', 'Duration', 'Participant_ID'])
# ... row: [filename, f"{t1:.3f}", f"{t2:.3f}", f"{t2-t1:.3f}", participant_id]
```

**After:**
```python
header = ['File', 'Avatar_End'] + [f'Word{i+1}_Start' for i in range(NUM_WORDS)] + ['Participant_ID']
writer.writerow(header)
# ... row: [filename] + [f"{t:.3f}" for t in events] + [participant_id]

# Note: TIMESTAMP_OFFSET is no longer needed - remove or set to 0
```

### 11. Navigation Handler (on_change)
**File:** `app.py` (in `main()` function)

**Before:**
```python
on_change=lambda: st.session_state.update(current_event1=None, current_event2=None)
```

**After:**
```python
on_change=lambda: st.session_state.update(current_events=[None] * (NUM_WORDS + 1))
```

### 12. Prev/Next Button Handlers
**File:** `app.py` (in `main()` function)

Both handlers need to reset events to None:
```python
st.session_state.current_events = [None] * (NUM_WORDS + 1)
```

---

## CSV File Requirements

### Current CSV Format (3 trials with animal mapping):
| ParticipantId | end_of_avatar_voice_lion | start_of_word_lion | end_of_avatar_voice_rhino | start_of_word_rhino | ... |
|---------------|-------------------------|-------------------|--------------------------|--------------------|----|
| tr1           | 2.5                     | 3.0               | 2.8                      | 3.2                | ... |

### New CSV Format (1 trial, simplified):
| ParticipantId | end_of_avatar_voice | start_of_word1 | start_of_word2 | start_of_word3 | start_of_word4 | start_of_word5 |
|---------------|---------------------|----------------|----------------|----------------|----------------|----------------|
| tr1           | 2.5                 | 3.0            | 3.5            | 4.0            | 4.5            | 5.0            |

*(No more animal suffixes - single trial, same columns for all participants)*

---

## Implementation Order

1. **Phase 1: Core Data Structures**
   - Add constants (`NUM_WORDS`, `WORD_LIST`)
   - Update session state initialization
   - Update `get_current_values()` function

2. **Phase 2: UI Components**
   - Update timestamp input section (6 sliders)
   - Update audio player regions
   - Update navigation handlers

3. **Phase 3: Save/Display/Export**
   - Update save button functionality
   - Update saved timestamp display
   - Update CSV export

4. **Phase 4: Testing**
   - Test with sample audio files
   - Verify cache loading/saving works
   - Verify CSV export format

---

## Backward Compatibility

- **Cache**: None - assume fresh cache file with proper 6-value format
- **CSV Fallback**: Removed entirely - no backward compatibility needed
- **TIMESTAMP_OFFSET**: Can be set to 0 or removed since there's no CSV source to offset from
