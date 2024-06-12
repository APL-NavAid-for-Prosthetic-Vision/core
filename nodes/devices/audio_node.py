#!/usr/bin/env python

# Python Imports
from turtle import position
import numpy as np
import time
import os, sys
from openal import audio, al, alc, loaders
from threading import Lock
import copy

# ROS Imports
import rospy

# Custom Imports
from core.srv import PlayAudioSrv, PlayAudioSrvRequest, PlayAudioSrvResponse
from core.msg import Audio3D, AudioSource, AudioListener, PlayAudio, AudioPhrase, AudioPhraseSegment
from core.tts.TTSGoogle import TTSGoogle


################################################################################
# 1. receive messages from ROS topics
# 2. plays audio optionally using OpenAL (for 3D)
################################################################################
class AudioNode:

    # Initializer
    def __init__(self):

        self.print_audio_to_terminal = True

        self.engine = TTSGoogle()
        self.playing_lock = Lock()

        # set up audio drivers
        self.sink = audio.SoundSink()
        self.sink.activate()

        # disable distance-based sound attenuation
        #  NOTE: this must be done after calling sink.activate() because sink.activate() overrides this setting
        al.alDistanceModel(al.AL_NONE)

        # bookkeeping
        self.src_file_dir: str = os.path.dirname(os.path.realpath(__file__))
        self.text_dir: str = os.path.realpath(os.path.join(self.src_file_dir, "../../src/core/tts/text"))
        self.audio_file_dir: str = os.path.realpath(os.path.join(self.src_file_dir, "../../src/core/tts/audio_file"))

        self.processed_sounddata = {}  # Dictonary of processed audio: string -> sounddata: Sounddata
        self.load_pregenerated_audio()

        # ROS services
        #  don't enable audio service until pregenerated audio is done loading
        self.play_audio_service = rospy.Service('/feedback/playAudioSrv', PlayAudioSrv, self.play_audio_service_callback)

        # ROS subscribers
        rospy.Subscriber("/feedback/audioListener", AudioListener, self.audio_listener_callback, queue_size=1)
        rospy.Subscriber("/feedback/playAudio", PlayAudio, self.play_audio_callback, queue_size=1)
        
        #rospy.Subscriber("/feedback/audio3d", Audio3D, self.audio3d_callback, queue_size=1)
        #rospy.Subscriber("/feedback/audioSource", AudioSource, self.audio_source_callback, queue_size=1)

    def load_pregenerated_audio(self):
        """
        Loads in all previously created sounds into the source maps
        """
        
        rospy.loginfo(f"Loading pre-generated audio from {self.text_dir}:")
        for filename in os.listdir(self.text_dir):
            # load file
            rospy.loginfo(f"  loading {filename}")
            file_path = os.path.join(self.text_dir, filename)
            audio_segment = self.engine.load_audio_segment_from_file(file_path)
            if audio_segment is None:
                continue
            sounddata = self.engine.audio_segment_to_sounddata(audio_segment)
            # add data to map, removing the .mp3 descriptor for sound from generated text
            desc = filename.replace('.mp3', '').replace('_', ' ')
            self.processed_sounddata[desc] = sounddata
        
        rospy.loginfo(f"Loading pre-generated audio from {self.audio_file_dir}:")
        for filename in os.listdir(self.audio_file_dir):
            # load file
            rospy.loginfo(f"  loading {filename}")
            file_path = os.path.join(self.audio_file_dir, filename)
            audio_segment = self.engine.load_audio_segment_from_file(file_path)
            if audio_segment is None:
                continue
            sounddata = self.engine.audio_segment_to_sounddata(audio_segment)
            # add data to map, keeping the .mp3 description for sound from audio file
            desc = filename.replace('_', ' ')
            self.processed_sounddata[desc] = sounddata


    def create_sounddata_from_phrase_segment(self, segment: AudioPhraseSegment, directory: str=None):
        """
        Generates audio clip (sounddata) from tts engine and creates audio source (position/orientation)
        """

        if directory is None:
            directory = segment.element_type

        # get audio segment data
        if segment.element_type == "text":
            audio_segment = self.engine.create_audio_segment_from_text(segment.element, directory)

        elif segment.element_type == "audio_file":
            file_path = os.path.join(self.audio_file_dir, segment.element)
            audio_segment = self.engine.load_audio_segment_from_file(file_path)
        
        else:
            raise TypeError(f"create_sounddata_from_phrase_segment(): Invalid element_type {segment.element_type}")
        
        # clip end of audio segment as specified
        if segment.clip_end_seconds > 0:
            if segment.clip_end_seconds*1000 >= len(audio_segment):
                raise RuntimeError("Audio clipping amount exceeds length of audio segment")
            audio_segment = audio_segment[:-int(segment.clip_end_seconds*1000)]

        # apply volume adjust as specified
        if segment.volume_adjust_db != 0:
            audio_segment = audio_segment + segment.volume_adjust_db

        # convert to OpenAL sound data
        sounddata = self.engine.audio_segment_to_sounddata(audio_segment)

        # store for future retrieval
        self.processed_sounddata[segment.element] = sounddata

        return sounddata
        

    def create_sounddata_and_source(self, phrase: AudioPhrase):
        """
        Creates a text to speech audio clip and source if it doesn't already exist
        """
        final_sounddata = None
        for segment in phrase.segments:
            
            if segment.element in self.processed_sounddata:
                sounddata = self.processed_sounddata[segment.element]
            else:
                sounddata = self.create_sounddata_from_phrase_segment(segment)

            if final_sounddata == None:
                final_sounddata = copy.copy(sounddata)
            else:
                final_sounddata.data += sounddata.data
                final_sounddata.size += sounddata.size

        source = audio.SoundSource()
        source.position = phrase.position

        return source, final_sounddata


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
        self.play_audio(msg)


    def play_audio_service_callback(self, req: PlayAudioSrvRequest) -> PlayAudioSrvResponse:
        """
        Like play_audio_callback, except returns a service acknowledgement when playback is complete
        """
        self.play_audio(req.msg)
        return PlayAudioSrvResponse()


    def play_audio(self, msg: PlayAudio):

        #print("Playing Audio:")
        #print(msg)

        if self.print_audio_to_terminal:
            rospy.loginfo(f"Playing Audio: {msg.phrases}")

        # wait for prior playback to complete (in case of multi-threaded calls)
        with self.playing_lock:

            if msg.use_spatial_sound:

                # generate audio sources
                sources = []
                source_state_map = {} #a map of source and its current state (i.e. playing, complete, paused), for use with parrallel/sequential processing
                for i, phrase in enumerate(msg.phrases):

                    source, sounddata = self.create_sounddata_and_source(phrase)

                    self.queue_source(source, sounddata)
                    sources.append(source)
                    source_state_map[source] = al.ALint(0)

                self.wait_for_silence() # block until silence

                # play audio sources
                if msg.sequential: # play each phrase in turn
                    for id, source in enumerate(sources):

                        self.sink.play(source)
                        self.sink.update()
                        state = al.ALint(0)
                        
                        self.update_source_state(source, state)
                        while(state.value == al.AL_PLAYING):
                            self.update_source_state(source, state)
                            time.sleep(0.01)

                else: # play all phrases simultaneously
                    self.sink.play(sources)
                    self.sink.update()

                    while al.AL_PLAYING in [state.value for state in source_state_map.values()]:
                        for source, state in source_state_map.items():
                            self.update_source_state(source, state)
                        time.sleep(0.02)
            
            else:
                # To implement non-spatial-sound mode in the same way, we need a parallel set of maps
                # for storing pregenerated audio_segments as we have for storing sounddata;
                # A cleaner but less efficient implementation would just store the audio_segments and
                # convert to sounddata each time it is used for spatial sound
                raise RuntimeError("audio_node: implementation not complete for PlayAudio.use_spatial_sound = False")
                
                # self.engine.speak(msg.phrases[0].elements[0], use_spatial_sound=False)
                #return
        
        #print("Done\n")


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
    #     if msg.text in self.processed_sounddata:
    #         source, soundata = self.processed_sounddata[msg.text]
    #         source.position = [msg.position.x, msg.position.y, msg.position.z]


# main function
if __name__ == '__main__':
    
    run_test_script = False

    rospy.init_node('audio_node', anonymous=True)
    
    an = AudioNode()
    if not run_test_script:
        rospy.spin()
        pass
    

    ### TEST SCRIPT ###

    else:
        #al.alDistanceModel(al.AL_NONE)
        #print(f"  __main__ alGetInteger(AL_DISTANCE_MODEL {al.alGetInteger(al.AL_DISTANCE_MODEL)}")

        pub_play_audio = rospy.Publisher("/feedback/playAudio", PlayAudio, queue_size=1)

        # wait for node to initialize
        rospy.rostime.wallsleep(3.0)

        msg = AudioListener()
        msg.position = [0,0,0]
        msg.orientation = [1,0,0, 0,0,1]
        msg.velocity = [0,0,0]
        an.audio_listener_callback(msg)

        msg = PlayAudio()
        msg.use_spatial_sound = True
        msg.seq_id = 0
        msg.sequential = True
        
        # segments = []
        # segment = AudioPhraseSegment()
        # segment.element = "notification_sound_1_short.mp3"
        # segment.element_type = "audio_file"
        # segment.clip_end_seconds = 0.31
        # segment.volume_adjust_db = 5.0
        # segments.append(segment)

        # segment = AudioPhraseSegment()
        # segment.element = "11 o'clock at 1 feet"
        # segment.element_type = "text"
        # segment.clip_end_seconds = 0.31
        # segment.volume_adjust_db = 5.0
        # segments.append(segment)

        # segment = AudioPhraseSegment()
        # segment.element = "and"
        # segment.element_type = "text"
        # segment.clip_end_seconds = 0.31
        # segment.volume_adjust_db = 5.0
        # segments.append(segment)

        # segment = AudioPhraseSegment()
        # segment.element = "1 o'clock at 6 feet"
        # segment.element_type = "text"
        # segment.clip_end_seconds = 0.31
        # segment.volume_adjust_db = 5.0
        # segments.append(segment)

        # phrase = AudioPhrase()
        # phrase.segments = segments

        # try:
        #     inc = 0
        #     while not rospy.core.is_shutdown():
        #         rospy.rostime.wallsleep(0.25)
        #         an.wait_for_silence()

        #         inc = inc + 1
        #         inc = inc % 10
        #         pos = [0, inc - 5, 0]

        #         msg.seq_id = msg.seq_id + 1

        #         phrase.position = pos
        #         msg.phrases = [phrase]

        #         print(msg)
        #         pub_play_audio.publish(msg)

        # except KeyboardInterrupt:
        #     print("keyboard interrupt, shutting down")
        #     rospy.core.signal_shutdown('keyboard interrupt')


        try:
            # pre-generate audio for all expected positions
            oclock_angles = ['9','10','11','12','1','2','3']
            distances = ['1','2','3','4','5','6','7','8']
            for oclock in oclock_angles:
                for distance in distances:

                    segment = AudioPhraseSegment()
                    segment.element = f"{oclock} o'clock at {distance} feet"
                    segment.element_type = "text"
                    segment.clip_end_seconds = 0.31
                    segment.volume_adjust_db = 5.0

                    phrase = AudioPhrase()
                    phrase.segments = [segment]
                    msg.phrases = [phrase]

                    an.wait_for_silence()
                    
                    print(msg)
                    pub_play_audio.publish(msg)

                    rospy.rostime.wallsleep(2.0)

                    if rospy.core.is_shutdown():
                        break
                
                if rospy.core.is_shutdown():
                    break

        except KeyboardInterrupt:
            print("keyboard interrupt, shutting down")
            rospy.core.signal_shutdown('keyboard interrupt')
