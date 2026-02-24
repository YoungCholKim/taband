import array
import math
import struct
import wave
import random
import os

def generate_kick(filename):
    sample_rate = 44100
    duration = 0.5
    num_samples = int(sample_rate * duration)
    
    # A kick starts at a high frequency and drops rapidly
    start_freq = 150.0
    end_freq = 40.0
    decay = 10.0
    
    f = wave.open(filename, 'wb')
    f.setnchannels(1)
    f.setsampwidth(2)
    f.setframerate(sample_rate)
    
    phase = 0.0
    for i in range(num_samples):
        t = i / float(sample_rate)
        
        # Exponential frequency decay
        freq = end_freq + (start_freq - end_freq) * math.exp(-decay * t)
        phase += 2.0 * math.pi * freq / sample_rate
        
        # Envelope: sharp attack, exponential decay
        env = math.exp(-6.0 * t)
        
        sample = math.sin(phase) * env
        
        # Clip
        sample = max(-1.0, min(1.0, sample))
        val = int(sample * 32767)
        f.writeframes(struct.pack('<h', val))
    f.close()

def generate_snare(filename):
    sample_rate = 44100
    duration = 0.3
    num_samples = int(sample_rate * duration)
    
    f = wave.open(filename, 'wb')
    f.setnchannels(1)
    f.setsampwidth(2)
    f.setframerate(sample_rate)
    
    body_freq = 180.0
    phase = 0.0
    
    for i in range(num_samples):
        t = i / float(sample_rate)
        
        # Body sine wave
        phase += 2.0 * math.pi * body_freq / sample_rate
        body = math.sin(phase) * math.exp(-15.0 * t)
        
        # High pass / noise (snare wires)
        noise = (random.random() * 2.0 - 1.0) * math.exp(-10.0 * t)
        
        sample = (body * 0.4) + (noise * 0.6)
        
        sample = max(-1.0, min(1.0, sample))
        val = int(sample * 32767)
        f.writeframes(struct.pack('<h', val))
    f.close()

def generate_hihat(filename):
    sample_rate = 44100
    duration = 0.1 # Very short for closed hihat
    num_samples = int(sample_rate * duration)
    
    f = wave.open(filename, 'wb')
    f.setnchannels(1)
    f.setsampwidth(2)
    f.setframerate(sample_rate)
    
    for i in range(num_samples):
        t = i / float(sample_rate)
        
        # High-frequency noise
        noise = random.random() * 2.0 - 1.0
        
        # Very sharp envelope
        env = math.exp(-30.0 * t)
        
        sample = noise * env
        sample = max(-1.0, min(1.0, sample))
        val = int(sample * 32767)
        f.writeframes(struct.pack('<h', val))
    f.close()

def generate_bass_note(filename, freq, is_slap=False):
    sample_rate = 44100
    duration = 0.8
    num_samples = int(sample_rate * duration)
    
    f = wave.open(filename, 'wb')
    f.setnchannels(1)
    f.setsampwidth(2)
    f.setframerate(sample_rate)
    
    phase = 0.0
    for i in range(num_samples):
        t = i / float(sample_rate)
        
        # Fundamental sine wave
        phase += 2.0 * math.pi * freq / sample_rate
        body = math.sin(phase)
        
        # Add some harmonics for bass tone (triangle-ish)
        body += 0.3 * math.sin(phase * 2) 
        body += 0.1 * math.sin(phase * 3)
        
        # Envelope: quick attack, steady decay
        env = math.exp(-3.0 * t)
        
        sample = body * env * 0.7  # scale down
        
        if is_slap:
            # Slap has a sharp click/pop and a tighter envelope
            noise = (random.random() * 2.0 - 1.0) * math.exp(-25.0 * t)
            sample += noise * 0.4
            sample *= math.exp(-1.5 * t)  # decay slightly faster
            
        # Clip
        sample = max(-1.0, min(1.0, sample))
        val = int(sample * 32767)
        f.writeframes(struct.pack('<h', val))
    f.close()

def create_default_drumset(directory):
    path = os.path.join(directory, "drumkits", "default")
    os.makedirs(path, exist_ok=True)
    
    generate_kick(os.path.join(path, "kick.wav"))
    generate_snare(os.path.join(path, "snare.wav"))
    generate_hihat(os.path.join(path, "hihat.wav"))
    
    # Generate bass notes
    bass_path = os.path.join(path, "bass")
    os.makedirs(bass_path, exist_ok=True)
    
    # E1, A1, D2, G2
    base_freqs = {
        'E': 41.20,
        'A': 55.00,
        'D': 73.42,
        'G': 98.00
    }
    
    print("Generating bass frequencies...", end='', flush=True)
    for string_name, base_f in base_freqs.items():
        for fret in range(25): # 0 to 24
            # Equal temperament
            freq = base_f * (2.0 ** (fret / 12.0))
            
            # Normal note
            norm_name = os.path.join(bass_path, f"bass_{string_name}_{fret}.wav")
            generate_bass_note(norm_name, freq, is_slap=False)
            
            # Slap note
            slap_name = os.path.join(bass_path, f"bass_{string_name}_{fret}_slap.wav")
            generate_bass_note(slap_name, freq, is_slap=True)
            
    print("\nGenerated default drumset at: " + path)

if __name__ == "__main__":
    create_default_drumset(".")
