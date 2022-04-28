#!/usr/bin/env python

# Python Imports

import os
import sys
import numpy as np
import math
import time

from openal import enable_audio_feedback, al, loaders

class AudioLandmark:
    def __init__(self) -> None:
        #create a mapping of landmark id to objects
        #create a list of landmarks within a threshold
        #have the ability for user to query location/announcements of all objects
        #update the sound position while its talking
        #try https://docs.panda3d.org/1.10/python/programming/audio/3d-audio

        self.frequency = 1
        self.curr_time = time.time()
        self.wavsound = loaders.load_wav_file("bloop_x.wav")
        self.sink = audio.SoundSink()
        self.sink.activate()
        self.source = audio.SoundSource()
        

    def process(self, body_pos_map, body_look_dir_map, landmark_locations):
        

        if time.time() - self.curr_time < 1/self.frequency:
            return

        self.curr_time = time.time()
        print(f"WE ARE AT POSITION {body_pos_map}")
        self.sink.listener.position = body_pos_map
        self.sink.listener.orientation = [
            body_look_dir_map[0], # listener look direction
            body_look_dir_map[1], # ''
            0, # ''
            0, 0, 1]

        self.sink.listener.velocity = [0, 0, 0]
        self.sink.process_listener()
        self.play_sounds(landmark_locations)




    def play_sounds(self, locations):

        # sources = []
        # for location in locations:
        #     source = audio.SoundSource()
        #     source.position = list(location)
        #     source.bufferqueue.clear()
        #     source.queue(self.wavsound)
        #     sources.append(source)
        
        # print("sources: ", sources[0])
        
        # self.source = audio.SoundSource()
        # self.source.position = list(location)
        # self.source.bufferqueue.clear()
        # self.source.queue(self.wavsound)
        
        # self.sink.update()
        # self.sink.play(self.source)
        # self.sink.update()
        if len(locations) == 0:
            return

        self.source.position = locations[0]
        print(f"Playing sound at position {locations[0]}")
        self.source.bufferqueue.clear()
        self.source.queue(self.wavsound)
        self.sink.update()

        self.sink.play(self.source)
        self.sink.update()

        state = al.ALint(0)
        al.alGetSourcei(list(self.sink._sids.keys())[0], al.AL_SOURCE_STATE, state)
        while(state.value == al.AL_PLAYING):
            al.alGetSourcei(list(self.sink._sids.keys())[0], al.AL_SOURCE_STATE, state)
            time.sleep(0.01)

        