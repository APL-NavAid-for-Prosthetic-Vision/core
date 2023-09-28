# #!/usr/bin/env python

# Python Imports
import pyttsx3
import os, sys
from typing import List, Tuple
from pydub import AudioSegment, playback
import time

from openal import audio, loaders, al


# Custom Imports
from core.tts.TTSEngine import TTSEngine

################################################################################
# TTSPyttsx3: Text to speech using pyttsx3
################################################################################
class TTSPyttsx3(TTSEngine):

    # Initializer
    def __init__(self):

        # Create engine
        self.engine = pyttsx3.init()
        
        # Set engine properties
        self.engine.setProperty('rate', 100)
        self.engine.setProperty('voice', 'english-us')

        # Set directory path
        self.file_dir: str = os.path.dirname(os.path.realpath(__file__))
        
        # Call super class init
        super(TTSPyttsx3, self).__init__()


    # Convert text to speech
    def convert(self, text: str, directory: str="tmp", force_regen: bool=False) -> AudioSegment:

        # Save text to speech to file
        
        # if not os.path.exists(os.path.join(self.file_dir, f"{text}_pyttsx3_tmp.wav")):
        #     # with open(os.path.join(self.file_dir, f"{text}_pyttsx3_tmp.wav"), 'w') as f:
        #     #     pass
        #     self.engine.save_to_file(text, os.path.join(self.file_dir, f"{text}_pyttsx3_tmp.wav"))
        #     self.engine.runAndWait()
        
        dir_path: str = os.path.join(self.file_dir, directory)
        audio_path: str = os.path.join(dir_path, f"{text.replace(' ', '_')}_pyttsx3.wav")        

        if not os.path.exists(audio_path) or force_regen:

            # generate text to speech, saving to file
            self.engine.save_to_file(text, audio_path)    
            self.engine.proxy.endLoop(self.engine._driverLoop)
            self.engine._inLoop = False
            self.engine.runAndWait()
            print(f"TTSPyttsx3: created file: {audio_path}")

        return AudioSegment.from_wav(audio_path)

        # load text to speech data
        #sound: AudioSegment = AudioSegment.from_wav(os.path.join(self.file_dir, f"{text}_pyttsx3_tmp.wav"))
        # if return_segment:
        #     return sound
        # else:
        #     data: List[int] = sound.get_array_of_samples()
        #     frame_rate: int = sound.frame_rate
        #     return (bytes(data), 1, 16, len(bytes(data)), frame_rate)


# main functions
if __name__ == '__main__':
    
    tts_engine: TTSPyttsx3 = TTSPyttsx3()
    tts_engine.speak(text="This is text to speech test one.", location=[2, 0, 0], force_regen=True)
    tts_engine.speak(text="This is text to speech test two.", location=[-2, 0, 0], force_regen=True)