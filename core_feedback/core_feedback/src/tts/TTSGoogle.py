#!/usr/bin/env python

# Python Imports
from gtts import gTTS
import os

# Custom Imports
from TTSEngine import TTSEngine

################################################################################
# TTSGoogle
################################################################################
class TTSGoogle(TTSEngine):


    # Initializer
    def __init__(self, lang='en', slow=False):

        self.lang = lang
        self.slow = slow
        self.dir_path = os.path.join(os.path.dirname(os.path.realpath(__file__)), "tmp")


    # Save Audio
    def save(self, text, filename):

        obj = gTTS(text=text, lang=self.lang, slow=self.slow)
        obj.save(os.path.join(self.dir_path, filename))

    # Set Realtime Value
    def speak(self, text, location=[0, 0, 0]):

        obj = gTTS(text=text, lang=self.lang, slow=self.slow)
        obj.save(os.path.join(self.dir_path, "gtts_tmp.mp3"))
        os.system("mpg123 -q " + os.path.join(self.dir_path, "gtts_tmp.mp3"))


# main function
if __name__ == '__main__':
    
    tts_engine = TTSGoogle()
    tts_engine.save(text="This is a text to speech test.", filename="gtts_test.mp3")
    tts_engine.speak(text="This is a text to speech test.")