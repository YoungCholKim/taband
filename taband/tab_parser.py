import re

class TabParser:
    def __init__(self):
        self.instruments = {}
        self.grid_size = 0

    def parse(self, tab_string):
        """
        Parses an ASCII drum tab string into a structured format.
        Example:
        HH|x-x-x-x-x-x-x-x-|
        SD|----o-------o---|
        BD|o-------o-------|
        """
        lines = tab_string.strip().split('\n')
        self.instruments = {}
        self.grid_size = 0
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Match Instrument|pattern| or without the trailing pipe, and an optional multiplier like (x4) or x4
            # We allow spaces in the instrument name so tags like "A " still match.
            match = re.match(r'^([A-Z0-9_ ]+)\|(.*?)\|?(?:\s*\(?[xX\*](\d+)\)?)?$', line)
            if match:
                inst = match.group(1).strip().upper()
                pattern = match.group(2)
                multiplier = int(match.group(3)) if match.group(3) else 1
                
                # Remove any internal measure separators from the pattern, so they aren't counted as rests
                pattern = pattern.replace('|', '')
                
                # Apply the multiplier to repeat the sequence
                pattern = pattern * multiplier
                
                # Convert pattern to a list of hits (keeping characters) or rests (None)
                hits = []
                skip_next = 0
                for i, char in enumerate(pattern):
                    if skip_next > 0:
                        skip_next -= 1
                        hits.append(None)
                        continue
                        
                    if inst in ['G', 'D', 'A', 'E']:
                        if char.isdigit():
                            note = char
                            j = i + 1
                            while j < len(pattern) and (pattern[j].isdigit() or pattern[j].lower() == 's'):
                                note += pattern[j].lower()
                                skip_next += 1
                                j += 1
                            hits.append(note)
                        else:
                            hits.append(None)
                    else:
                        if char.lower() in ['x', 'o', 'f', 'g', 'b', 'd']:
                            hits.append(char.lower())
                        else:
                            hits.append(None)
                        
                # Merge if instrument already exists (e.g. multi-line tabs for the same instrument)
                if inst in self.instruments:
                    self.instruments[inst].extend(hits)
                else:
                    self.instruments[inst] = hits
                    
        # Calculate maximum grid size based on the final assembled instruments arrays
        self.grid_size = 0
        for inst, hits in self.instruments.items():
            if len(hits) > self.grid_size:
                self.grid_size = len(hits)
                
        return self.instruments, self.grid_size
