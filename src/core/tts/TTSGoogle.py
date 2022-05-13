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
from core.tts.TTSEngine import TTSEngine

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
        self.dir_path: str = os.path.join(os.path.dirname(os.path.realpath(__file__)), "objects")

        # Call super class init
        super(TTSGoogle, self).__init__()


    # Convert text to speech
    def convert(self, text: str, return_segment=False, directory="objects") -> Tuple[bytes, int, int, int, int]:
        dir_path: str = os.path.join(os.path.dirname(os.path.realpath(__file__)), directory)

        text_path = os.path.join(dir_path, f"{text.replace(' ', '_')}_gtts.mp3")
        if not os.path.exists(text_path):

            # Save text to speech to file
            obj: gTTS = gTTS(text=text, lang=self.lang, slow=self.slow)
            obj.save(os.path.join(dir_path, f"{text.replace(' ', '_')}_gtts.mp3"))
            print(f"created file: {text_path}")

        # load text to speech data
        sound: AudioSegment = AudioSegment.from_mp3(os.path.join(dir_path, f"{text.replace(' ', '_')}_gtts.mp3"))
        if return_segment:
            return sound
        data: List[int] = sound.get_array_of_samples()
        frame_rate: int = sound.frame_rate
        return (bytes(data), 1, 16, len(bytes(data)), frame_rate)

    def load_from_file(self, filename):

        sound: AudioSegment = AudioSegment.from_mp3(filename)
        data: List[int] = sound.get_array_of_samples()
        frame_rate: int = sound.frame_rate
        return (bytes(data), 1, 16, len(bytes(data)), frame_rate)
            

# main function
if __name__ == '__main__':
    
    tts_engine: TTSGoogle = TTSGoogle()
    tts_engine.speak(text="This is a text to speech test.", location=[2, 0, 0])
    tts_engine.speak(text="This is a text to speech test.", location=[-2, 0, 0])