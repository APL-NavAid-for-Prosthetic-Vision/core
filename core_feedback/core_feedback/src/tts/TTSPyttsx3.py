# #!/usr/bin/env python

# Python Imports
import pyttsx3
import os, sys
from typing import List, Tuple
from pydub import AudioSegment, playback
import time

from openal import audio, loaders, al


# Custom Imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from TTSEngine import TTSEngine

################################################################################
# TTSPyttsx3: Text to speech using pyttsx3
################################################################################
class TTSPyttsx3(TTSEngine):


    # Initializer
    def __init__(self):

        # Create engine
        self.engine = pyttsx3.init()
        
        # Set engine properties
        self.engine.setProperty('rate', 150)
        self.engine.setProperty('voice', 'english-us')

        # Set directory path
        self.dir_path: str = os.path.join(os.path.dirname(os.path.realpath(__file__)), "tmp")
        
        # Call super class init
        super(TTSPyttsx3, self).__init__()


    # Convert text to speech
    def convert(self, text: str) -> Tuple[bytes, int, int, int, int]:

        # Save text to speech to file
        print("-"*50)
        print(text)
        print("-"*50)
        self.engine.save_to_file(text, os.path.join(self.dir_path, "pyttsx3_tmp.wav"))
        self.engine.proxy.endLoop(self.engine._driverLoop)
        self.engine._inLoop = False
        self.engine.runAndWait()

        # load text to speech data
        sound: AudioSegment = AudioSegment.from_wav(os.path.join(self.dir_path, "pyttsx3_tmp.wav"))
        data: List[int] = sound.get_array_of_samples()
        frame_rate: int = sound.frame_rate
        return (bytes(data), 1, 16, len(bytes(data)), frame_rate)


# main functions
if __name__ == '__main__':
    
    tts_engine: TTSPyttsx3 = TTSPyttsx3()
    tts_engine.speak(text="This is a text to speech test.", location=[2, 0, 0])
    tts_engine.speak(text="This is a text to speech test.", location=[-2, 0, 0])