#!/usr/bin/env python

# Python Imports
from gtts import gTTS
import os, sys
from pydub import AudioSegment, playback
from io import BytesIO
from typing import List, Tuple
import time

# Custom Imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from TTSEngine import TTSEngine

################################################################################
# TTSGoogle
################################################################################
class TTSGoogle(TTSEngine):


    # Initializer
    def __init__(self, lang='en', slow=False):

        self.lang: str = lang
        self.slow: bool = slow
        self.dir_path: str = os.path.join(os.path.dirname(os.path.realpath(__file__)), "tmp")


    def save(self, text: str, filename: str):

        obj: gTTS = gTTS(text=text, lang=self.lang, slow=self.slow)
        obj.save(os.path.join(self.dir_path, filename))


    def speak(self, text: str, location: list = [0, 0, 0]):

        obj: gTTS = gTTS(text=text, lang=self.lang, slow=self.slow)
        obj.save(os.path.join(self.dir_path, "gtts_tmp.mp3"))
        os.system("mpg123 -q " + os.path.join(self.dir_path, "gtts_tmp.mp3"))


    def convert(self, text: str) -> Tuple[List[int], int]:

        obj: gTTS = gTTS(text=text, lang=self.lang, slow=self.slow)
        obj.save(os.path.join(self.dir_path, "gtts_tmp.mp3"))
        sound: AudioSegment = AudioSegment.from_mp3(os.path.join(self.dir_path, "gtts_tmp.mp3"))
        data: List[int] = sound.get_array_of_samples()
        frame_rate: int = sound.frame_rate

        return (data, frame_rate)


# main function
if __name__ == '__main__':
    
    tts_engine: TTSGoogle = TTSGoogle()
    tts_engine.save(text="This is a text to speech test.", filename="gtts_test.mp3")
    tts_engine.speak(text="This is a text to speech test.")
    print(tts_engine.convert(text="This is a text to speech test."))