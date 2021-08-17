#!/usr/bin/env python

# Python Imports
from abc import ABC, abstractmethod
from typing import List, Tuple
from openal import audio, al
import time

################################################################################
# TTSEngine
################################################################################
class TTSEngine(ABC):


    # Initializer
    def __init__(self):

        self.sink = audio.SoundSink()
        self.sink.activate()
        self.source = audio.SoundSource()


    def speak(self, text: str, location: list = [0, 0, 0]):

        (data, channels, bitrate, size, frequency) = self.convert(text)
        sounddata = audio.SoundData(data, channels, bitrate, size, frequency)
        self.source.position = location
        self.source.bufferqueue.clear()
        self.source.queue(sounddata)
        self.sink.update()
        self.sink.play(self.source)
        self.sink.update()
        state = al.ALint(0)
        al.alGetSourcei(list(self.sink._sids.keys())[0], al.AL_SOURCE_STATE, state)
        while(state.value == al.AL_PLAYING):
            al.alGetSourcei(list(self.sink._sids.keys())[0], al.AL_SOURCE_STATE, state)
            time.sleep(0.1)


    @abstractmethod
    def convert(self, text: str) -> Tuple[bytes, int, int, int, int]:

        pass