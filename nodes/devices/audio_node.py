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
from core.srv import PlayAudioSrv, PlayAudioSrvRequest, PlayAudioSrvResponse
from core.msg import Audio3D, AudioSource, AudioListener, PlayAudio
from core.tts.TTSGoogle import TTSGoogle


################################################################################
# 1. receive Audio3D messages from "/feedback/audio3d" ROS topic
# 2. plays 3D audio using OpenAL
################################################################################
class AudioNode:


    # Initializer
    def __init__(self):

        rospy.init_node('audio_node', anonymous=True)

        self.engine = TTSGoogle()
        
        # set up audio drivers
        self.sink = audio.SoundSink()
        self.sink.activate()
        self.text_source_map = {}   # Dictonary of text: string -> Tuple(source: SoundSource, sounddata: Sounddata)

        self.init_sources()
        
        self.playing = False        # true when currently playing sounds 

        # ROS services
        self.play_audio_service = rospy.Service('/feedback/playAudioSrv', PlayAudioSrv, self.play_audio_service_callback)

        # ROS subscribers
        rospy.Subscriber("/feedback/audioListener", AudioListener, self.audio_listener_callback, queue_size=1)
        rospy.Subscriber("/feedback/playAudio", PlayAudio, self.play_audio_callback, queue_size=10)
        
        #rospy.Subscriber("/feedback/audio3d", Audio3D, self.audio3d_callback, queue_size=1)
        #rospy.Subscriber("/feedback/audioSource", AudioSource, self.audio_source_callback, queue_size=1)

    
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


    def create_source_from_text(self, text, directory="objects"):
        """
        Creates a text to speech audio clip (sounddata) and source (position/orientation) from the tts engine
        """
        source, sounddata = self.engine.create_source(text, directory=directory)
        self.text_source_map[text] = (source, sounddata)
        return self.text_source_map[text]


    def create_audio_source(self, text, position = None):
        """
        Creates a text to speech audio clip and source if it doesn't already exist
        """
        if text not in self.text_source_map.keys():
            source, sounddata = self.create_source_from_text(text, "landmarks")
        else:
            source, sounddata = self.text_source_map[text]
        
        if position is not None:
            source.position = position
    

    def audio_listener_callback(self, msg: AudioListener):
        """
        Updates the current listener position
        """
        self.sink.listener.position = msg.position
        self.sink.listener.orientation = msg.orientation
        self.sink.listener.velocity = msg.velocity
        self.sink.process_listener()
        #rospy.logerr(f"LISTENER UPDATED \nnew position: {self.sink.listener.position} \nnew orientation: {self.sink.listener.orientation}")


    def play_audio_callback(self, msg: PlayAudio):

        """
        General audio playback callback, takes in a playaudio message with words to say, position and whether to play them sequentially or parallel
        """

        self.play_audio(self, msg)


    def play_audio_service_callback(self, req: PlayAudioRequest) -> PlayAudioSrvResponse:

        """
        Like play_audio_callback, except returns a service acknowledgement when playback is complete
        """
        
        self.play_audio(self, req.msg)
        return PlayAudioSrvResponse()


    def play_audio(self, msg: PlayAudio):

        # wait for prior playback to complete (in case of multi-threaded call)
        while self.playing:
            rospy.logwarn("AudioNode: play_audio() called while another playback is still underway")
            time.sleep(0.02)

        self.playing = True
        if not msg.use_openal:
            self.engine.speak_no_al(msg.words[0])
            self.playing = False
            return
            
        positions = np.array(msg.positions).reshape(-1, 3) #reshape into multiple position arrays (because 2d arrays aren't compatible with ros messages)
        sources = []
        source_state_map = {} #a map of source and its current state (i.e. playing, complete, paused), for use with parrallel/sequential processing
        for i, text in enumerate(msg.words):
            #if you provide no positions, it will use the current positions in text:source map
            if len(positions > 0):
                self.create_audio_source(text, positions[i])
            else:
                self.create_audio_source(text)

            source, sounddata = self.text_source_map[text]
            self.queue_source(source, sounddata)
            sources.append(source)
            source_state_map[source] = al.ALint(0)

        self.wait_for_silence() # block until silence

        if msg.sequential:
            
            for id, source in enumerate(sources):
            
                self.sink.update()
                self.sink.play(source)
                self.sink.update()
                state = al.ALint(0)
                
                self.update_source_state(source, state)
                while(state.value == al.AL_PLAYING):
                    self.update_source_state(source, state)
                    time.sleep(0.01)
        else:
            self.sink.update()
            self.sink.play(sources)

            while al.AL_PLAYING in [state.value for state in source_state_map.values()]:
                for source, state in source_state_map.items():
                    self.update_source_state(source, state)
                time.sleep(0.02)
    
        self.playing = False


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
        else:
            state.value = al.AL_STOPPED


    def wait_for_silence(self):
        
        """
        Blocks until there are no sources that are currently playing in the soundsink
        """
        states = [al.ALint(0) for source in self.sink._sources] # create a list of ints representing state for each source
        for state in states: # initialize state to AL_PLAYING in order to enter the while loop
            state.value = al.AL_PLAYING 
        
        while al.AL_PLAYING in [state.value for state in states]: # loop until there are no AL_PLAYING states in the list
            for id, source in enumerate(self.sink._sources): # update the current state for each source
                sid = self.sink._sources[source] # get the sid for a source (for use in al functions [because al likes referencing things by id for some reason])
                al.alGetSourcei(sid, al.AL_SOURCE_STATE, states[id]) # python pass by reference: states[id] (ALint) is passed by reference and is updated with the current source's (sid) state. AL_SOURCE_STATE tells al which type of data to get
            time.sleep(0.01)
 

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


    # def audio_source_callback(self, msg):
    #     """
    #     Updates the position of a source for the corresponding text
    #     """
    #     if msg.text in self.text_source_map.keys():
    #         source, soundata = self.text_source_map[msg.text]
    #         source.position = [msg.position.x, msg.position.y, msg.position.z]


# main function
if __name__ == '__main__':
    
    an = AudioNode()

    rospy.spin()