#!/usr/bin/env python

# Python Imports
from gtts import gTTS
import os, sys
from pydub import AudioSegment, playback
import pydub
from io import BytesIO
from typing import List, Tuple
import time

from openal import audio, al

# Custom Imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from TTSEngine import TTSEngine

################################################################################
# TTSGoogle: Text to speech using gTTS
################################################################################
class TTSGoogle(TTSEngine):


    # Initializer
    def __init__(self, lang='en', slow=False):

        # Set text to speech params
        self.lang: str = lang
        self.slow: bool = slow

        # Set directory path
        self.dir_path: str = os.path.join(os.path.dirname(os.path.realpath(__file__)), "tmp")

        # Call super class init
        super(TTSGoogle, self).__init__()


    # Convert text to speech
    def convert(self, text: str) -> Tuple[bytes, int, int, int, int]:

        # Save text to speech to file
        obj: gTTS = gTTS(text=text, lang=self.lang, slow=self.slow)
        obj.save(os.path.join(self.dir_path, "gtts_tmp.mp3"))

        # load text to speech data
        sound: AudioSegment = AudioSegment.from_mp3(os.path.join(self.dir_path, "gtts_tmp.mp3"))
        data: List[int] = sound.get_array_of_samples()
        frame_rate: int = sound.frame_rate
        return (bytes(data), 1, 16, len(bytes(data)), frame_rate)


# main function
if __name__ == '__main__':
    
    tts_engine: TTSGoogle = TTSGoogle()
    tts_engine.speak(text="This is a text to speech test.", location=[2, 0, 0])
    tts_engine.speak(text="This is a text to speech test.", location=[-2, 0, 0])