#!/usr/bin/env python

# Python Imports
import numpy as np
import time
from openal import audio, al, loaders


# ROS Imports
import rospy

# Custom Imports
from core.msg import Audio3D


################################################################################
# 1. receive Audio3D messages from "/feedback/audio3d" ROS topic
# 2. plays 3D audio using OpenAL
################################################################################
class AudioNode:

    # Initializer
    def __init__(self):

        # Start Node
        rospy.init_node('audio_node', anonymous=True)

        self.wavsound = loaders.load_wav_file("beep.wav")
        self.sink = audio.SoundSink()
        self.sink.activate()
        self.source = audio.SoundSource()

        # Subscribers
        rospy.Subscriber("/feeback/audio3d", Audio3D, self.audio3d_callback, queue_size = 1)

        # Keep python alive
        rospy.spin()


    # Audio Callback
    def audio3d_callback(self, msg: Audio3D):
        
        if len(msg.sink.orientation) != 6:
            rospy.logerr(f"audio3d_callback: sink.orientation field must have 6 elements but it has {len(msg.sink.orientation)} elements")
            return

        # setup sink
        self.sink.listener.position = [msg.sink.position.x, msg.sink.position.y, msg.sink.position.z]
        self.sink.listener.orientation = msg.sink.orientation
        self.sink.listener.velocity = [msg.sink.velocity.x, msg.sink.velocity.y, msg.sink.velocity.z]
        self.sink.process_listener()

        # setup source
        self.source.position = [msg.source.position.x, msg.source.position.y, msg.source.position.z]
        self.source.bufferqueue.clear()
        self.source.queue(self.wavsound)
        self.sink.update()

        # play sound
        self.sink.play(self.source)
        self.sink.update()

        state = al.ALint(0)
        al.alGetSourcei(list(self.sink._sids.keys())[0], al.AL_SOURCE_STATE, state)
        while(state.value == al.AL_PLAYING):
            al.alGetSourcei(list(self.sink._sids.keys())[0], al.AL_SOURCE_STATE, state)
            time.sleep(0.01)


    #makes a source ready to be played
    def queue_source(self, source, sounddata):
        source.bufferqueue.clear()
        source.queue(sounddata)

    def play_sounds(self, close_landmarks: dict):
        sources = []
        source_state_map = {}
        for id, location in close_landmarks.items():
            if id not in self.landmark_sources_map.keys():
                continue
            source, sounddata = self.landmark_sources_map[id]
            source.position = location
            self.queue_source(source, sounddata)
            sources.append(source)
            source_state_map[source] = al.ALint(0)


        
        self.sink.update()
        self.sink.play(sources)
        self.sink.update()

        for source, state in source_state_map.items():
            self.update_source_state(source, state)

        while al.AL_PLAYING in [state.value for state in source_state_map.values()]:
            for source, state in source_state_map.items():
                self.update_source_state(source, state)
            time.sleep(0.02)

# main function
if __name__ == '__main__':
    
    an = AudioNode()