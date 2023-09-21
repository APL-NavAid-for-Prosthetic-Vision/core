#!/usr/bin/env python

# Python Imports
from turtle import position
import numpy as np
import time
import os, sys
from openal import audio, al, loaders
from threading import Lock

# ROS Imports
import rospy

# Custom Imports
from core.srv import PlayAudioSrv, PlayAudioSrvRequest, PlayAudioSrvResponse
from core.msg import Audio3D, AudioSource, AudioListener, PlayAudio, AudioPhrase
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
        self.playing_lock = Lock()

        # bookkeeping
        self.src_file_dir: str = os.path.dirname(os.path.realpath(__file__))
        self.text_dir: str = os.path.realpath(os.path.join(self.src_file_dir, "../../src/core/tts/text"))
        self.audio_file_dir: str = os.path.realpath(os.path.join(self.src_file_dir, "../../src/core/tts/audio_file"))

        self.text_sounddata_map = {}       # Dictonary of text generated sounds: string -> Tuple(source: SoundSource, sounddata: Sounddata)
        self.audio_file_sounddata_map = {} # Dictionary of audio file sounds: string -> Tuple(source: SoundSource, sounddata: Sounddata)
        self.load_pregenerated_sources()
        
        # ROS services
        self.play_audio_service = rospy.Service('/feedback/playAudioSrv', PlayAudioSrv, self.play_audio_service_callback)

        # ROS subscribers
        rospy.Subscriber("/feedback/audioListener", AudioListener, self.audio_listener_callback, queue_size=1)
        rospy.Subscriber("/feedback/playAudio", PlayAudio, self.play_audio_callback, queue_size=10)
        
        #rospy.Subscriber("/feedback/audio3d", Audio3D, self.audio3d_callback, queue_size=1)
        #rospy.Subscriber("/feedback/audioSource", AudioSource, self.audio_source_callback, queue_size=1)


    def load_pregenerated_sources(self):
        """
        Loads in all previously created sounds into the source maps
        """
        
        for filename in os.listdir(self.text_dir):
            # load file
            file_path = os.path.join(self.text_dir, filename)
            source, sounddata = self.engine.create_source_from_file(file_path)
            # add data to map
            desc = filename.replace('.mp3', '').replace('_', ' ')
            self.text_sounddata_map[desc] = sounddata
        
        for filename in os.listdir(self.audio_file_dir):
            # load file
            file_path = os.path.join(self.audio_file_dir, filename)
            source, sounddata = self.engine.create_source_from_file(file_path)
            # add data to map
            desc = filename.replace('_', ' ')
            self.audio_file_sounddata_map[desc] = sounddata
        

    # def create_source_from_text(self, text, directory="objects"):
    #     """
    #     Creates a text to speech audio clip (sounddata) and source (position/orientation) from the tts engine
    #     """
    #     source, sounddata = self.engine.create_source_from_text(text, directory=directory)
    #     self.text_sounddata_map[text] = (source, sounddata)
    #     return self.text_sounddata_map[text]

    # def create_audio_source(self, text, position = None):
    #     """
    #     Creates a text to speech audio clip and source if it doesn't already exist
    #     """
    #     if text not in self.text_sounddata_map.keys():
    #         source, sounddata = self.create_source_from_text(text, "landmarks")
    #     else:
    #         source, sounddata = self.text_sounddata_map[text]
        
    #     if position is not None:
    #         source.position = position


    def create_sounddata_from_element(self, element, element_type, directory=None):
        """
        Createss audio clip (sounddata) and source (position/orientation) from the tts engine
        """

        if directory is None:
            directory = element_type

        if element_type == "text":
            print(f"calling engine.create_source_from_text: element {element}, directory {directory}....")
            source, sounddata = self.engine.create_source_from_text(element, directory)
            print(f"  ....len(sounddata.data): {len(sounddata.data)}")
            self.text_sounddata_map[element] = sounddata

        elif element_type == "audio_file":

            file_path = os.path.join(self.audio_file_dir, element)
            source, sounddata = self.engine.create_source_from_file(file_path)
            self.audio_file_sounddata_map[element] = sounddata

        else:
            rospy.logerr("create_sounddata_from_element()- ERROR: Invalid element_type!")
            raise TypeError(f"create_sounddata_from_element(): Invalid element_type {element_type}")
        
        return sounddata
        

    def create_audio_source(self, phrase, position = None):
        """
        Creates a text to speech audio clip and source if it doesn't already exist
        """
        final_sounddata = None
        for element, element_type in zip(phrase.elements, phrase.element_types):
            
            if element_type == 'text':
                if element not in self.text_sounddata_map.keys():
                    print(f"calling create_sounddata_from_element: {element}...")
                    sounddata = self.create_sounddata_from_element(element, element_type)
                else:
                    print(f"load text_sounddata_map: {element}...")
                    sounddata = self.text_sounddata_map[element]
                print(f"  ...len(sounddata.data): {len(sounddata.data)}")
            
            elif element_type == 'audio_file':
                if element not in self.audio_file_sounddata_map.keys():
                    sounddata = self.create_sounddata_from_element(element, element_type)
                else:
                    sounddata = self.audio_file_sounddata_map[element]

            if final_sounddata == None:
                print(f"final_sounddata = sounddata")
                final_sounddata = sounddata
            else:
                print(f"final_sounddata.data += sounddata.data")
                final_sounddata.data += sounddata.data

            # if position is not None:
            #     source.position = position

        print(f"final_sounddata.size: {final_sounddata.size}")
        print(f"len(final_sounddata.data): {len(final_sounddata.data)}")
        final_sounddata.size = len(final_sounddata.data)

        final_source = audio.SoundSource()
        if position is not None:
            final_source.position = position

        return final_source, final_sounddata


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


    def play_audio_service_callback(self, req: PlayAudioSrvRequest) -> PlayAudioSrvResponse:

        """
        Like play_audio_callback, except returns a service acknowledgement when playback is complete
        """
        
        rospy.logwarn(f"play_audio_service_callback: req.msg:\n{req.msg}")
        
        self.play_audio(req.msg)
        return PlayAudioSrvResponse()


    def play_audio(self, msg: PlayAudio):

        # wait for prior playback to complete (in case of multi-threaded call)
        with self.playing_lock:

            # if not msg.use_openal:
            #     if len(msg.phrases) > 1:
            #         rospy.logerr("Audio for use_openal=False only supports using one phrase at a time")
            #     self.engine.speak_no_al(msg.phrases[0].elements[0])
            #     return
                
            # generate audio sources
            positions = np.array(msg.positions).reshape(-1, 3) #reshape into multiple position arrays (because 2d arrays aren't compatible with ros messages)
            sources = []
            source_state_map = {} #a map of source and its current state (i.e. playing, complete, paused), for use with parrallel/sequential processing
            for i, phrase in enumerate(msg.phrases):

                print(f"calling create_audio_source:\n phrase:\n{phrase} \n position: {positions[i]}")
                source, sounddata = self.create_audio_source(phrase, positions[i])

                self.queue_source(source, sounddata)
                sources.append(source)
                source_state_map[source] = al.ALint(0)

            self.wait_for_silence() # block until silence

            # play audio sources
            if msg.sequential: # play each phrase in turn
                for id, source in enumerate(sources):
                    print("  playing source {id}")
                    self.sink.update()
                    self.sink.play(source)
                    self.sink.update()
                    state = al.ALint(0)
                    
                    self.update_source_state(source, state)
                    while(state.value == al.AL_PLAYING):
                        self.update_source_state(source, state)
                        time.sleep(0.01)
                    print("  done playing source {id}")

            else: # play all phrases simultaneously
                print("  playing all sources")
                self.sink.update()
                self.sink.play(sources)
                self.sink.update()

                while al.AL_PLAYING in [state.value for state in source_state_map.values()]:
                    for source, state in source_state_map.items():
                        self.update_source_state(source, state)
                    time.sleep(0.02)
                print("  done playing all sources")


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
    #     if msg.text in self.text_sounddata_map.keys():
    #         source, soundata = self.text_sounddata_map[msg.text]
    #         source.position = [msg.position.x, msg.position.y, msg.position.z]


# main function
if __name__ == '__main__':
    
    an = AudioNode()

    rospy.spin()