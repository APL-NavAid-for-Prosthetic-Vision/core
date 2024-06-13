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

    #pub_play_audio = rospy.Publisher("/feedback/playAudio", PlayAudio, queue_size=1)

    # wait for node to initialize
    #rospy.rostime.wallsleep(3.0)

    # set listener postion
    msg = AudioListener()
    msg.position = [0,0,0]
    msg.orientation = [1,0,0, 0,0,1]
    msg.velocity = [0,0,0]
    an.audio_listener_callback(msg)

    # build audio service request
    msg = PlayAudio()
    msg.use_spatial_sound = True
    msg.seq_id = 0
    msg.sequential = True

    try:
        # oclock_angles = ['9','10','11','12','1','2','3']
        # distances = ['2','3','4','5','6','7','8']

        oclock_angles = ['6']
        distances = ['7']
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
                
                # play audio
                print(f"Pregenerating {msg}")
                an.play_audio_callback(msg)
                #pub_play_audio.publish(msg)

                rospy.rostime.wallsleep(2.0)

                if rospy.core.is_shutdown():
                    break
            
            if rospy.core.is_shutdown():
                break

    except KeyboardInterrupt:
        print("keyboard interrupt, shutting down")
        rospy.core.signal_shutdown('keyboard interrupt')
