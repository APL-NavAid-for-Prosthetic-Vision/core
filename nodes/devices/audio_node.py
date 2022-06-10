#!/usr/bin/env python



# Python Imports
from turtle import position
import numpy as np
import time
import os, sys
from openal import audio, al, loaders

# ROS Imports
import rospy

# Custom Imports
from core.msg import Audio3D, AudioSource, AudioListener, PlayAudio
from core.tts.TTSGoogle import TTSGoogle


################################################################################
# 1. receive Audio3D messages from "/feedback/audio3d" ROS topic
# 2. plays 3D audio using OpenAL
################################################################################
class AudioNode:

    # Initializer
    def __init__(self):

        # Start Node
        rospy.init_node('audio_node', anonymous=True)
        self.engine = TTSGoogle()
        

        self.sink = audio.SoundSink()
        self.sink.activate()
        self.text_source_map = {}   #Dictonary of text: string -> Tuple(source: SoundSource, sounddata: Sounddata)
        self.init_sources()

        self.playing = False        #audio_node is currently playing sounds
        
        # Subscribers
        #rospy.Subscriber("/feedback/audio3d", Audio3D, self.audio3d_callback, queue_size=1)
        rospy.Subscriber("/feedback/audioListener", AudioListener, self.audio_listener_callback, queue_size=1)
        rospy.Subscriber("/feedback/audioSource", AudioSource, self.audio_source_callback, queue_size=1)
        rospy.Subscriber("/feedback/playAudio", PlayAudio, self.play_audio_callback, queue_size=1)
        # Keep python alive
        rospy.spin()

    
    def init_sources(self):
        """
        Loads in all previously created sounds into the text_source_map
        """
        dir_path: str = os.path.realpath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "../../src/core/tts/landmarks"))
        for filename in os.listdir(dir_path):
            text = filename.replace('_gtts.mp3', '').replace('_', ' ')
            file = os.path.realpath(os.path.join(os.path.dirname(os.path.realpath(__file__)), f"../../src/core/tts/landmarks/{filename}"))
            source, sounddata = self.engine.create_source_from_file(file)
            self.text_source_map[text] = (source, sounddata)
        
        #rospy.logerr(f"SOURCES {self.text_source_map}")
        
            
    def audio_source_callback(self, msg):
        """
        
        """
        if msg.text in self.text_source_map.keys():
            source, soundata = self.text_source_map[msg.text]
            source.position = [msg.position.x, msg.position.y, msg.position.z]


    def create_source_from_text(self, text, directory="objects"):
        self.text_source_map[text] = self.engine.create_source(text, directory=directory)
        return self.text_source_map[text]

    def create_audio_source(self, text, position = None):
        if text not in self.text_source_map.keys():
            source, sounddata = self.create_source_from_text(text, "landmarks")
        else:
            source, sounddata = self.text_source_map[text]
        
        if position != None:
            source.position = position
    

    def audio_listener_callback(self, msg):
        self.sink.listener.position = msg.position
        self.sink.listener.orientation = msg.orientation
        self.sink.listener.velocity = msg.velocity
        self.sink.process_listener()
        #rospy.logerr(f"LISTENER UPDATED \nnew position: {self.sink.listener.position} \nnew orientation: {self.sink.listener.orientation}")

    def play_audio_callback(self, msg):


        rospy.logerr(f"play_audio: {msg.seq_id}")
        # if self.playing:
        #     return

        self.playing = True
        #rospy.logerr(f"{msg.words}")
        positions = np.array(msg.positions).reshape(-1, 3)
        sources = []
        source_state_map = {}
        for i, text in enumerate(msg.words):
            #rospy.logerr(f"{text}")
            if len(positions > 0):
                self.create_audio_source(text, positions[i])
            else:
                self.create_audio_source(text)

            source, sounddata = self.text_source_map[text]
            self.queue_source(source, sounddata)
            sources.append(source)
            source_state_map[source] = al.ALint(0)


        self.wait_for_silence()

        if msg.sequential:
            
            for id, source in enumerate(sources):
                if id == 0:
                    continue
                print(f"play source {id}")
                self.sink.update()
                self.sink.play(source)
                self.sink.update()
                state = al.ALint(0)
                
                self.update_source_state(source, state)
                while(state.value == al.AL_PLAYING):
                    self.update_source_state(source, state)
                    time.sleep(0.01)
                time.sleep(0.5)
                print(f"end source {id}")
        
        else:

            self.sink.update()
            self.sink.play(sources)
            

            while al.AL_PLAYING in [state.value for state in source_state_map.values()]:
                for source, state in source_state_map.items():
                    self.update_source_state(source, state)
                time.sleep(0.02)
            
                
    
        self.playing = False
        rospy.logerr(f"  done: {msg.seq_id}")

    # Audio Callback
    # def audio3d_callback(self, msg: Audio3D):
        
    #     if len(msg.sink.orientation) != 6:
    #         rospy.logerr(f"audio3d_callback: sink.orientation field must have 6 elements but it has {len(msg.sink.orientation)} elements")
    #         return

    #     # setup sink
    #     self.sink.listener.position = msg.position
    #     self.sink.listener.orientation = msg.sink.orientation
    #     self.sink.listener.velocity = [msg.sink.velocity.x, msg.sink.velocity.y, msg.sink.velocity.z]
    #     self.sink.process_listener()

    #     # setup source
    #     self.source.position = [msg.source.position.x, msg.source.position.y, msg.source.position.z]
    #     self.source.bufferqueue.clear()
    #     self.source.queue(self.wavsound)
    #     self.sink.update()

    #     # play sound
    #     self.sink.play(self.source)
    #     self.sink.update()

    #     state = al.ALint(0)
    #     al.alGetSourcei(list(self.sink._sids.keys())[0], al.AL_SOURCE_STATE, state)
    #     while(state.value == al.AL_PLAYING):
    #         al.alGetSourcei(list(self.sink._sids.keys())[0], al.AL_SOURCE_STATE, state)
    #         time.sleep(0.01)


    def queue_source(self, source, sounddata):
        """
        Makes a source ready to be played.
        """

        source.bufferqueue.clear()
        source.queue(sounddata)


    def update_source_state(self, source, state):
        """
        Gets the corresponding source and sets the state flag passed in.
        If the source doesn't exist, set state value to stopped.
        """
        if source in self.sink._sources:
            sid = self.sink._sources[source]
            al.alGetSourcei(sid, al.AL_SOURCE_STATE, state)
            return
        state.value = al.AL_STOPPED

    def wait_for_silence(self):
        
        states = [al.ALint(0) for source in self.sink._sources]
        for state in states:
            state.value = al.AL_PLAYING
        rospy.logerr(states)
        while al.AL_PLAYING in [state.value for state in states]:
            rospy.logerr(states)
            for id, source in enumerate(self.sink._sources):
                sid = self.sink._sources[source]
                al.alGetSourcei(sid, al.AL_SOURCE_STATE, states[id])
            time.sleep(0.01)
 

    

# main function
if __name__ == '__main__':
    
    an = AudioNode()