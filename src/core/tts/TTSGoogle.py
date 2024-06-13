#!/usr/bin/env python

# Python Imports
from gtts import gTTS
from gtts.tts import gTTSError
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
    def convert(self, text: str, directory: str="tmp", force_regen=False) -> AudioSegment:
        
        dir_path: str = os.path.join(self.file_dir, directory)
        audio_path: str = os.path.join(dir_path, f"{text.replace(' ', '_')}_TTSGoogle.mp3")

        if not os.path.exists(audio_path) or force_regen:

            # generate text to speech
            #print(f"TTSGoogle: generate audio for '{text}'")
            obj: gTTS = gTTS(text=text, lang=self.lang, slow=self.slow)
        
            # save to file
            try:
                #print(f"TTSGoogle: creating file: {audio_path}")
                obj.save(audio_path)
            except gTTSError:
                print(f"\nText-to-speech failed for {text}, no audio file created")
                # delete invalid file
                try:
                    os.remove(audio_path)
                except:
                    pass
                return None
        
        return AudioSegment.from_mp3(audio_path)

        # # load text to speech data
        # sound: AudioSegment = AudioSegment.from_mp3(audio_path)
        # if return_segment:
        #     return sound
        # else:
        #     data: List[int] = sound.get_array_of_samples()
        #     frame_rate: int = sound.frame_rate
        #     return (bytes(data), 1, 16, len(bytes(data)), frame_rate)


# main function
if __name__ == '__main__':
    
    tts_engine: TTSGoogle = TTSGoogle()
    tts_engine.speak(text="This is text to speech test one.", location=[2, 0, 0], force_regen=True)
    tts_engine.speak(text="This is text to speech test two.", location=[-2, 0, 0], force_regen=True)