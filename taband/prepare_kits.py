import os
import shutil

drum_kits_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Drum Kits")

# Categories and keywords to match
categories = {
    'kick': ['kick', 'bd'],
    'snare': ['snr', 'snare', 'sd'],
    'open_hihat': ['ophat', 'openhat', 'oh'],
    'hihat': ['clhat', 'hat', 'hh', 'ch'],  # match hat, but we'll prioritize open_hihat first
    'rim': ['rim'],
    'crash': ['crash', 'cr'],
    'ride': ['ride', 'rd'],
    'tom': ['tom'],
    'clap': ['clap', 'cp'],
    'perc': ['perc']
}

def get_category(filename):
    lower_name = filename.lower()
    for cat, keywords in categories.items():
        if cat == 'hihat' and any(k in lower_name for k in categories['open_hihat']):
            continue # Skip if it's an open hihat
            
        for kw in keywords:
            if kw in lower_name:
                return cat
    return None

for root, dirs, files in os.walk(drum_kits_dir):
    if root == drum_kits_dir:
        continue # Skip the base directory itself
        
    wav_files = [f for f in files if f.lower().endswith('.wav')]
    if not wav_files:
        continue
        
    print(f"Processing folder: {root}")
    
    # Track which categories we've fulfilled in this folder
    fulfilled = {}
    to_delete = []
    
    # Sort files to ensure we get '-01' or '01' first
    wav_files.sort()
    
    for f in wav_files:
        cat = get_category(f)
        if cat and cat not in fulfilled:
            fulfilled[cat] = f
        else:
            to_delete.append(f)
            
    # Rename fulfilled files
    for cat, original_file in fulfilled.items():
        old_path = os.path.join(root, original_file)
        new_path = os.path.join(root, f"{cat}.wav")
        # If the old path and new path are the same, don't rename
        if old_path != new_path:
            # Handle case where new_path might already exist in the list of files to process
            if os.path.exists(new_path) and original_file.lower() != f"{cat}.wav":
                 to_delete.append(f"{cat}.wav") # We will overwrite it, so it's conceptually deleted
                 os.remove(new_path)
            os.rename(old_path, new_path)
            print(f"  Renamed {original_file} -> {cat}.wav")
            
    # Delete unused files
    for f in to_delete:
        try:
            old_path = os.path.join(root, f)
            if os.path.exists(old_path):
                os.remove(old_path)
        except Exception as e:
            pass
            
    print(f"  Kept: {list(fulfilled.keys())}")

