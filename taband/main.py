import os
import argparse
from tab_parser import TabParser
from audio_engine import AudioEngine
from player import TimingController
from generate_sounds import create_default_drumset

def get_available_kits(base_dir):
    kits = []
    
    # Check default drumkits
    default_dir = os.path.join(base_dir, "drumkits")
    if os.path.exists(default_dir):
        for d in os.listdir(default_dir):
            if os.path.isdir(os.path.join(default_dir, d)):
                kits.append({"name": d, "path": os.path.join(default_dir, d), "type": "Internal"})
                
    # Check custom Drum Kits
    custom_dir = os.path.join(base_dir, "Drum Kits")
    if os.path.exists(custom_dir):
        for d in os.listdir(custom_dir):
            if os.path.isdir(os.path.join(custom_dir, d)):
                kits.append({"name": d, "path": os.path.join(custom_dir, d), "type": "Custom"})
                
    return kits

def get_available_tabs(base_dir):
    tabs_dir = os.path.join(base_dir, "tabs")
    if not os.path.exists(tabs_dir):
        os.makedirs(tabs_dir)
        
    tabs = []
    for f in os.listdir(tabs_dir):
        if f.lower().endswith('.tab'):
            tabs.append(f)
    return tabs, tabs_dir

def interactive_menu(base_dir):
    print("====================================")
    print("        Drum Tab Player Menu        ")
    print("====================================")
    
    # 1. Select Tab
    tabs, tabs_dir = get_available_tabs(base_dir)
    selected_tab_file = None
    
    if tabs:
        print("\n[ Select Drum Tab (.tab) ]")
        print("0: [Use default built-in string]")
        for i, t in enumerate(tabs):
            print(f"{i+1}: {t}")
        
        while True:
            choice = input(f"Select a tab (0-{len(tabs)}): ").strip()
            if not choice:
                break
            try:
                choice_idx = int(choice)
                if choice_idx == 0:
                    break
                elif 1 <= choice_idx <= len(tabs):
                    selected_tab_file = tabs[choice_idx-1]
                    break
            except ValueError:
                pass
            print("Invalid selection. Try again.")
    else:
        print("\nNo .tab files found in directory. Using default built-in string.")

    # 2. Select Drum Kit
    kits = get_available_kits(base_dir)
    selected_kit = None
    selected_kit_path = None
    
    if kits:
        print("\n[ Select Drum Kit ]")
        for i, k in enumerate(kits):
            print(f"{i+1}: {k['name']} ({k['type']})")
            
        while True:
            choice = input(f"Select a kit (1-{len(kits)}) [default: 1]: ").strip()
            if not choice:
                selected_kit = kits[0]['name']
                selected_kit_path = kits[0]['path']
                break
            try:
                choice_idx = int(choice)
                if 1 <= choice_idx <= len(kits):
                    selected_kit = kits[choice_idx-1]['name']
                    selected_kit_path = kits[choice_idx-1]['path']
                    break
            except ValueError:
                pass
            print("Invalid selection. Try again.")
    else:
        selected_kit = "default"
        selected_kit_path = os.path.join(base_dir, "drumkits", "default")
        print("\nNo kits found. Will generate default synthetic kit.")

    # 3. Select BPM
    print("\n[ Select BPM ]")
    bpm = 120
    while True:
        choice = input("Enter BPM (default: 120): ").strip()
        if not choice:
            break
        try:
            bpm = int(choice)
            if bpm > 0:
                break
            print("BPM must be positive.")
        except ValueError:
            print("Please enter a valid number.")
            
    # 4. Select Volume Mix
    print("\n[ Select Audio Mix ]")
    drum_vol = 0.8
    bass_vol = 1.0
    
    val = input(f"Enter Drum Volume (0.0 to 1.0) [default: {drum_vol}]: ").strip()
    if val:
        try: drum_vol = float(val)
        except ValueError: pass
        
    val = input(f"Enter Bass Volume (0.0 to 1.0) [default: {bass_vol}]: ").strip()
    if val:
        try: bass_vol = float(val)
        except ValueError: pass

    return selected_tab_file, tabs_dir, selected_kit, selected_kit_path, bpm, drum_vol, bass_vol

DEFAULT_TAB = """
HH|x-x-x-x-x-x-x-x-|
SD|----o-------o---|
BD|o-------o-------|
"""

DEFAULT_MAPPING = {
    # Kicks
    'BD': 'kick.wav',
    'B': 'kick.wav',
    'KICK': 'kick.wav',
    
    # Snares
    'SD': 'snare.wav',
    'S': 'snare.wav',
    'SNARE': 'snare.wav',
    
    # Hi-Hats
    'HH': 'hihat.wav',
    'H': 'hihat.wav',
    'HIHAT': 'hihat.wav',
    'CH': 'hihat.wav',
    'HH_OPEN': 'open_hihat.wav',
    'OH': 'open_hihat.wav',
    
    # Toms
    'T1': 'tom.wav',
    'HT': 'tom.wav',  # high tom
    'T2': 'tom.wav',
    'MT': 'tom.wav',  # mid tom
    'T3': 'tom.wav',
    'FT': 'tom.wav',  # floor tom
    'TOM': 'tom.wav',
    
    # Cymbals
    'CC': 'crash.wav',
    'C': 'crash.wav',
    'CR': 'crash.wav',
    'CRASH': 'crash.wav',
    'RC': 'ride.wav',
    'R': 'ride.wav',
    'RIDE': 'ride.wav',
    
    # Percussion
    'RIM': 'rim.wav',
    'CLAP': 'clap.wav',
    'CP': 'clap.wav',
    'PERC': 'perc.wav',
    'CB': 'perc.wav',
}

def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Check if CLI args are passed, if so, we can optionally use them, 
    # but for now we enforce the interactive menu to satisfy the requirement
    tab_file, tabs_dir, kit_name, active_drumkit_path, bpm, drum_vol, bass_vol = interactive_menu(base_dir)

    print("\n====================================")
    print(f"Loading Kit: {kit_name}")
    print(f"Target BPM:  {bpm}")
    print(f"Audio Mix:   Drums={drum_vol}, Bass={bass_vol}")
    if tab_file:
        print(f"Tab File:    {tab_file}")
    print("====================================\n")

    # 1. Provide default sounds if not present
    if not os.path.exists(os.path.join(active_drumkit_path, "kick.wav")):
        print(f"Drumset '{kit_name}' not found or missing kick.wav. Generating default synthetic sounds...")
        create_default_drumset(base_dir)

    # 2. Get Tab String
    tab_string = DEFAULT_TAB
    if tab_file:
        file_path = os.path.join(tabs_dir, tab_file)
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                tab_string = f.read()
        except Exception as e:
            print(f"Error reading file {file_path}: {e}")
            return
    
    print("--- Tab ---")
    print(tab_string.strip())
    print("-----------")

    # 3. Parse Tab
    parser = TabParser()
    instruments_map, grid_size = parser.parse(tab_string)
    
    if grid_size == 0 or len(instruments_map) == 0:
        print("Error: Could not parse tab or tab is empty.")
        return
        
    print(f"Parsed {len(instruments_map)} instruments over a grid of {grid_size} steps.")

    # 4. Init Audio Engine
    try:
        audio_engine = AudioEngine()
    except Exception as e:
        print(f"Failed to initialize audio engine (Is pygame installed?): {e}")
        return
        
    audio_engine.load_drumset(active_drumkit_path, DEFAULT_MAPPING)
    audio_engine.set_volumes(drum_vol, bass_vol)

    # 5. Play Sequence
    try:
        player = TimingController(bpm=bpm)
        player.play_sequence(instruments_map, grid_size, audio_engine)
    except KeyboardInterrupt:
        print("\nPlayback stopped by user.")

if __name__ == "__main__":
    main()
