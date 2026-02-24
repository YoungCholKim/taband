import pygame
import os

class AudioEngine:
    def __init__(self):
        # Initialize pygame mixer with standard audio parameters for low latency
        # frequency: 44100, size: -16 (16-bit), channels: 2 (stereo), buffer: 512
        pygame.mixer.pre_init(44100, -16, 2, 512)
        pygame.mixer.init()
        # Set number of channels to allow many sounds concurrently
        pygame.mixer.set_num_channels(32)
        
        self.sounds = {}
        self.drumset_path = ""

    def load_drumset(self, drumset_path, mapping):
        """
        Loads the WAV files for the specified drumset and mapping.
        mapping: {'HH': 'hihat.wav', 'SD': 'snare.wav', 'BD': 'kick.wav'}
        """
        self.drumset_path = drumset_path
        self.sounds = {}
        
        for inst, filename in mapping.items():
            filepath = os.path.join(drumset_path, filename)
            if os.path.exists(filepath):
                self.sounds[inst] = pygame.mixer.Sound(filepath)
            else:
                print(f"Warning: Sound file not found for instrument '{inst}': {filepath}")
                
        # Automatically load all synthesized bass sounds from the default bass directory
        # We always read from drumkits/default/bass no matter what drum set is currently selected.
        bass_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "drumkits", "default", "bass")
        if os.path.exists(bass_dir):
            for f in os.listdir(bass_dir):
                if f.endswith('.wav') and f.startswith('bass_'):
                    # e.g., bass_E_12.wav -> BASS_E_12
                    inst_name = f.replace('bass_', 'BASS_').replace('.wav', '').upper()
                    self.sounds[inst_name] = pygame.mixer.Sound(os.path.join(bass_dir, f))

    def set_volumes(self, drum_vol, bass_vol):
        """
        Sets the relative volume levels (0.0 to 1.0) for drums and bass.
        """
        for name, sound in self.sounds.items():
            if name.startswith('BASS_'):
                sound.set_volume(bass_vol)
            else:
                sound.set_volume(drum_vol)

    def play_instruments(self, instruments):
        """
        Plays the given list of instruments concurrently.
        instruments: List of instrument abbreviations, e.g., ['HH', 'BD']
        """
        for inst in instruments:
            if inst in self.sounds:
                # Find an available channel and play the sound
                self.sounds[inst].play()
