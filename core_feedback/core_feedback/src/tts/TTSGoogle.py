#!/usr/bin/env python

# Python Imports
from gtts import gTTS
import os, sys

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


    # Save Audio
    def save(self, text: str, filename: str):

        obj: gTTS = gTTS(text=text, lang=self.lang, slow=self.slow)
        obj.save(os.path.join(self.dir_path, filename))

    # Set Realtime Value
    def speak(self, text: str, location: list = [0, 0, 0]):

        obj: gTTS = gTTS(text=text, lang=self.lang, slow=self.slow)
        obj.save(os.path.join(self.dir_path, "gtts_tmp.mp3"))
        os.system("mpg123 -q " + os.path.join(self.dir_path, "gtts_tmp.mp3"))


# main function
if __name__ == '__main__':
    
    tts_engine: TTSGoogle = TTSGoogle()
    tts_engine.save(text="This is a text to speech test.", filename="gtts_test.mp3")
    tts_engine.speak(text="This is a text to speech test.")