import time

class TimingController:
    def __init__(self, bpm):
        self.bpm = bpm
        # 1 grid step = 16th note
        # 1 beat = quarter note = 4 * 16th notes
        # Seconds per beat = 60 / BPM
        # Seconds per 16th note = (60 / BPM) / 4
        self.step_delay = 60.0 / float(self.bpm) / 4.0

    def play_sequence(self, instruments_map, grid_size, audio_engine):
        """
        Iterates over the grid and triggers audio hits based on the BPM calculation.
        """
        print(f"\nStarting playback at {self.bpm} BPM...")
        print(f"16th note delay: {self.step_delay:.4f} seconds")
        
        for step in range(grid_size):
            hits_this_step = []
            
            for inst, pattern in instruments_map.items():
                if step < len(pattern) and pattern[step] is not None:
                    char = pattern[step]
                    # Special parsing for Hi-Hat open/close notation
                    if inst in ['HH', 'H', 'HIHAT'] and char == 'o':
                        hits_this_step.append('HH_OPEN')
                    elif inst in ['G', 'D', 'A', 'E']:
                        if str(char).endswith('s'):
                            fret = str(char)[:-1]
                            hits_this_step.append(f'BASS_{inst}_{fret}_SLAP')
                        else:
                            hits_this_step.append(f'BASS_{inst}_{char}')
                    else:
                        hits_this_step.append(inst)
            
            # Trigger audio concurrently for this step
            if hits_this_step:
                audio_engine.play_instruments(hits_this_step)
            
            # Visual output via console
            hit_str = ", ".join(hits_this_step) if hits_this_step else "-"
            print(f"Step {step+1:02d}: {hit_str}")
            
            # Determine precise sleep compensation could be added here for production
            # For simplicity, time.sleep is used as requested.
            time.sleep(self.step_delay)
            
        print("Playback finished.")
