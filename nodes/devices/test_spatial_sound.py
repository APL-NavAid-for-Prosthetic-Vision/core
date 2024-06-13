#!/usr/bin/env python

# Python Imports

import rospy

from core.msg import AudioListener, PlayAudio, AudioPhrase, AudioPhraseSegment
from audio_node import AudioNode


# main function
if __name__ == '__main__':

    rospy.init_node('pregen_tts_audio_node', anonymous=True)
    

    ### TEST SCRIPT ###

    an = AudioNode()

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
    
    segments = []
    segment = AudioPhraseSegment()
    segment.element = "notification_sound_1_short.mp3"
    segment.element_type = "audio_file"
    segment.clip_end_seconds = 0.31
    segment.volume_adjust_db = 5.0
    segments.append(segment)

    segment = AudioPhraseSegment()
    segment.element = "11 o'clock at 1 feet"
    segment.element_type = "text"
    segment.clip_end_seconds = 0.31
    segment.volume_adjust_db = 5.0
    segments.append(segment)

    segment = AudioPhraseSegment()
    segment.element = "and"
    segment.element_type = "text"
    segment.clip_end_seconds = 0.31
    segment.volume_adjust_db = 5.0
    segments.append(segment)

    segment = AudioPhraseSegment()
    segment.element = "1 o'clock at 6 feet"
    segment.element_type = "text"
    segment.clip_end_seconds = 0.31
    segment.volume_adjust_db = 5.0
    segments.append(segment)

    phrase = AudioPhrase()
    phrase.segments = segments

    try:
        inc = 0
        while not rospy.core.is_shutdown():
            rospy.rostime.wallsleep(0.25)
            an.wait_for_silence()

            inc = inc + 1
            inc = inc % 10
            pos = [0, inc - 5, 0]

            msg.seq_id = msg.seq_id + 1

            phrase.position = pos
            msg.phrases = [phrase]

            print(msg)
            pub_play_audio.publish(msg)

    except KeyboardInterrupt:
        print("keyboard interrupt, shutting down")
        rospy.core.signal_shutdown('keyboard interrupt')


