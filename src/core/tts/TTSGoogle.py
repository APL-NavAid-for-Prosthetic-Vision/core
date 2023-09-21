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
        self.file_dir: str = os.path.dirname(os.path.realpath(__file__))

        # Call super class init
        super(TTSGoogle, self).__init__()


    # Convert text to speech
    def convert(self, text: str, return_segment: bool=False, directory: str="tmp") -> Tuple[bytes, int, int, int, int]:
        
        dir_path: str = os.path.join(self.file_dir, directory)
        text_path: str = os.path.join(dir_path, f"{text.replace(' ', '_')}.mp3")

        if not os.path.exists(text_path):

            # generate text to speech
            obj: gTTS = gTTS(text=text, lang=self.lang, slow=self.slow)

            # save to file
            obj.save(text_path)
            print(f"created file: {text_path}")

        # load text to speech data
        sound: AudioSegment = AudioSegment.from_mp3(text_path)
        if return_segment:
            return sound
        else:
            data: List[int] = sound.get_array_of_samples()
            frame_rate: int = sound.frame_rate
            return (bytes(data), 1, 16, len(bytes(data)), frame_rate)

    
            

# main function
if __name__ == '__main__':
    
    tts_engine: TTSGoogle = TTSGoogle()
    tts_engine.speak(text="This is a text to speech test.", location=[2, 0, 0])
    tts_engine.speak(text="This is a text to speech test.", location=[-2, 0, 0])