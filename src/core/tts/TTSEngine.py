#!/usr/bin/env python

# Python Imports
from abc import ABC, abstractmethod
from typing import List, Tuple
from openal import audio, al
from pydub import AudioSegment
from pydub.playback import play
import time

################################################################################
# TTSEngine: Abstract base class for text to speech
################################################################################
class TTSEngine(ABC):


    # Initializer
    def __init__(self):

        # Create and activate device
        self.sink = audio.SoundSink()
        self.sink.activate()

        # Create sound source
        self.source = audio.SoundSource()


    # Speak the text at a given location (i.e. spatial sound using openal)
    def speak(self, text: str, location: list = [0, 0, 0]):

        # Convert text to speech
        (data, channels, bitrate, size, frequency) = self.convert(text)
        sounddata = audio.SoundData(data, channels, bitrate, size, frequency)

        # Set sound location
        self.source.position = location

        # Set speech as sound data
        self.source.bufferqueue.clear()
        self.source.queue(sounddata)
        self.sink.update()

        # Play sound
        self.sink.play(self.source)
        self.sink.update()

        # Wait until sound is done playing
        state = al.ALint(0)
        al.alGetSourcei(list(self.sink._sids.keys())[0], al.AL_SOURCE_STATE, state)
        while(state.value == al.AL_PLAYING):
            al.alGetSourcei(list(self.sink._sids.keys())[0], al.AL_SOURCE_STATE, state)
            time.sleep(0.1)


    def speak_no_al(self, text: str, directory="tmp"):
        sound = self.convert(text, True, directory)
        play(sound)

        
    def append_new_source(self, source_text, text, directory):

        # Convert text to speech
        old_segment = self.convert(text=source_text, return_segment=True, directory="tmp")
        new_segment = self.convert(text=text, return_segment=True, directory="tmp")
        combined_segment = old_segment.append(new_segment)
        _data: List[int] = combined_segment.get_array_of_samples()
        _frame_rate: int = combined_segment.frame_rate

        data, channels, bitrate, size, frequency = (bytes(_data), 1, 16, len(bytes(_data)), _frame_rate)
        sounddata = audio.SoundData(data, channels, bitrate, size, frequency)

        new_source = audio.SoundSource()
        new_source.bufferqueue.clear()

        return (new_source, sounddata)


    def create_source_from_text(self, text, directory="tmp"):
        
        # Convert text to speech
        print(f"calling self.convert:  text: {text}, directory: {directory} .....")
        (data, channels, bitrate, size, frequency) = self.convert(text, directory=directory)
        print(f"  .....(channels, bitrate, size, frequency): {channels}, {bitrate}, {size}, {frequency}")
        sounddata = audio.SoundData(data, channels, bitrate, size, frequency)
        print(f"  .....sounddata.size: {sounddata.size}")
        
        source = audio.SoundSource()
        source.bufferqueue.clear()
        
        return (source, sounddata)


    def create_source_from_file(self, filename):
        
        # Load audio from file
        (data, channels, bitrate, size, frequency) = self._load_from_file(filename)
        sounddata = audio.SoundData(data, channels, bitrate, size, frequency)
        
        source = audio.SoundSource()
        source.bufferqueue.clear()

        return (source, sounddata)


    def _load_from_file(self, filename):

        if ".mp3" in filename:
            sound: AudioSegment = AudioSegment.from_mp3(filename)
        elif ".wav" in filename:
            sound: AudioSegment = AudioSegment.from_wav(filename)
        elif ".ogg" in filename:
            sound: AudioSegment = AudioSegment.from_ogg(filename)
        else:
            raise TypeError("Unsupported audio filetype")
            
        data: List[int] = sound.get_array_of_samples()
        frame_rate: int = sound.frame_rate
        return (bytes(data), 1, 16, len(bytes(data)), frame_rate)


    # Converts text to speech, must be implemented by sub classes
    @abstractmethod
    def convert(self, text: str, return_segment: bool, directory: str) -> Tuple[bytes, int, int, int, int]:

        pass

    