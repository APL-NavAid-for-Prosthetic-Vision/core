#!/usr/bin/env python

# Python Imports
import pyttsx3
import os
import time

# Custom Imports
from TTSEngine import TTSEngine

################################################################################
# TTSPyttsx3
################################################################################
class TTSPyttsx3(TTSEngine):


    # Initializer
    def __init__(self):

        self.engine = pyttsx3.init()
        self.dir_path = os.path.join(os.path.dirname(os.path.realpath(__file__)), "tmp")


    # Save Audio
    def save(self, text, filename):

        self.engine.save_to_file(text, os.path.join(self.dir_path, filename))
        self.engine.runAndWait()


    # Set Realtime Value
    def speak(self, text, location=[0, 0, 0]):
        self.engine.say(text)
        self.engine.runAndWait()



# main function
if __name__ == '__main__':
    
    tts_engine = TTSPyttsx3()
    tts_engine.speak(text="This is a text to speech test.")
    tts_engine.save(text="This is a text to speech test.", filename="pyttsx3_test.mp3")