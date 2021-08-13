# #!/usr/bin/env python

# Python Imports
import pyttsx3
import os, sys

# Custom Imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from TTSEngine import TTSEngine

################################################################################
# TTSPyttsx3
################################################################################
class TTSPyttsx3(TTSEngine):


    # Initializer
    def __init__(self):

        self.engine = pyttsx3.init()
        self.dir_path: str = os.path.join(os.path.dirname(os.path.realpath(__file__)), "tmp")

    # Save Audio
    def save(self, text: str, filename: str):

        self.engine.save_to_file(text, os.path.join(self.dir_path, filename))
        self.engine.runAndWait()


    # Set Realtime Value
    def speak(self, text: str, location: list = [0, 0, 0]):
        self.engine.say(text)
        self.engine.runAndWait()



# main function
if __name__ == '__main__':
    
    tts_engine: TTSPyttsx3 = TTSPyttsx3()
    tts_engine.speak(text="This is a text to speech test.")
    tts_engine.save(text="This is a text to speech test.", filename="pyttsx3_test.mp3")