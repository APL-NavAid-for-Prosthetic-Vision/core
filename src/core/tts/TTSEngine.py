#!/usr/bin/env python

# Python Imports
from abc import ABC, abstractmethod
from typing import List, Tuple
from openal import audio, al
from pydub import AudioSegment
from pydub.playback import play
import pydub.exceptions
import time
import os
import rospy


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
    def speak(self, text: str, directory: str="tmp", use_spatial_sound: bool=True, location: list=[0, 0, 0]):
        """
        Convert text to speech and play in 3D audio format
        """

        # Convert text to speech
        audio_segment = self.convert(text, directory)

        if use_spatial_sound:   # play with OpenAL

            # convert to OpenAL format
            sounddata = self.audio_segment_to_sounddata(audio_segment)

            # Set sound location
            self.source.position = location

            # Queue sounddata
            self.source.bufferqueue.clear()
            self.source.queue(sounddata)

            # Play sound
            self.sink.play(self.source)
            self.sink.update()

            # Wait until sound is done playing
            state = al.ALint(0)
            al.alGetSourcei(list(self.sink._sids.keys())[0], al.AL_SOURCE_STATE, state)
            while(state.value == al.AL_PLAYING):
                al.alGetSourcei(list(self.sink._sids.keys())[0], al.AL_SOURCE_STATE, state)
                time.sleep(0.1)
        
        else:   # play with pydub

            # play sound
            play(audio_segment)


    def create_audio_segment_from_text(self, text, directory="tmp"):
        """
        Convert text to speech and return sounddata in OpenAL format
        """
        # convert text to speech
        return self.convert(text, directory=directory)


    def load_sounddata_from_file(self, filename):
        """
        Load audio file in OpenAL format
        """
        audio_segment = self.load_audio_segment_from_file(filename)
        if audio_segment is not None:
            return self.audio_segment_to_sounddata(audio_segment)
        else:
            return None


    def load_audio_segment_from_file(self, filename):
        """
        Load audio file in pydub format
        """
        sound = None
        try:
            if ".mp3" in filename:
                sound: AudioSegment = AudioSegment.from_mp3(filename)
            elif ".wav" in filename:
                sound: AudioSegment = AudioSegment.from_wav(filename)
            elif ".ogg" in filename:
                sound: AudioSegment = AudioSegment.from_ogg(filename)
            else:
                raise TypeError("Unsupported audio filetype")
        
        except pydub.exceptions.CouldntDecodeError as e:
            
            rospy.logwarn(f"Play Audio Failed with Exception: {e}")

            # remove corrupted file
            try:
                rospy.logwarn(f"Attempting to remove audio file: {filename}")
                os.remove(filename)
            except FileNotFoundError:
                rospy.logwarn(f" ...{filename} not found")
        
        return sound


    def audio_segment_to_sounddata(self, audio_segment: AudioSegment) -> Tuple[bytes, int, int, int, int]:
        """
        Convert pydub to OpenAL format
        """
        data = bytes(audio_segment.get_array_of_samples())
        frequency: int = audio_segment.frame_rate   # Note: Google text-to-audio generates audio frequency = 24KHz
        size: int = len(bytes(data))
        channels: int = 1
        bitrate: int = 16
        return audio.SoundData(data, channels, bitrate, size, frequency)


    @abstractmethod
    def convert(self, text: str, directory: str, force_regen: bool) -> AudioSegment:
        """
        Converts text to speech and returns the generated AudioSegment;
        must be implemented by sub classes
        """
        pass

        
    # def append_new_source(self, source_text, text, directory: str="tmp"):
    #     # Convert text to speech
    #     old_segment = self.convert(text=source_text, directory=directory)
    #     new_segment = self.convert(text=text, directory=directory)
    #     combined_segment = old_segment.append(new_segment)
    #     _data: List[int] = combined_segment.get_array_of_samples()
    #     _frame_rate: int = combined_segment.frame_rate
    #     data, channels, bitrate, size, frequency = (bytes(_data), 1, 16, len(bytes(_data)), _frame_rate)
    #     sounddata = audio.SoundData(data, channels, bitrate, size, frequency)
    #     new_source = audio.SoundSource()
    #     new_source.bufferqueue.clear()
    #     return (new_source, sounddata)