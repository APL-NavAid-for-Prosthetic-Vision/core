# #!/usr/bin/env python

# Python Imports
import pyttsx3
import os, sys
from typing import List, Tuple
from pydub import AudioSegment, playback
import time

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


    def __del__(self):
        self.engine.stop()


    def save(self, text: str, filename: str):

        self.engine.save_to_file(text, os.path.join(self.dir_path, filename))
        self.engine.runAndWait()


    def speak(self, text: str, location: list = [0, 0, 0]):
        self.engine.say(text)
        self.engine.runAndWait()


    def convert(self, text: str) -> Tuple[List[int], int]:

        self.engine.save_to_file(text, os.path.join(self.dir_path, "pyttsx3_tmp.wav"))
        self.engine.runAndWait()
        sound: AudioSegment = AudioSegment.from_wav(os.path.join(self.dir_path, "pyttsx3_tmp.wav"))
        data: List[int] = sound.get_array_of_samples()
        frame_rate: int = sound.frame_rate

        return (data, frame_rate)


# main functions
if __name__ == '__main__':
    
    tts_engine1: TTSPyttsx3 = TTSPyttsx3()
    tts_engine1.speak(text="This is a text to speech test.")
    del(tts_engine1)
    tts_engine2: TTSPyttsx3 = TTSPyttsx3()
    tts_engine2.save(text="This is a text to speech test.", filename="pyttsx3_test.mp3")
    del(tts_engine2)
    tts_engine3: TTSPyttsx3 = TTSPyttsx3()
    print(tts_engine3.convert(text="This is a text to speech test."))
    del(tts_engine3)