#!/usr/bin/env python

# Python Imports

import os
import rospy

from core.msg import AudioListener, PlayAudio, AudioPhrase, AudioPhraseSegment
from audio_node import AudioNode


# main function
if __name__ == '__main__':

    rospy.init_node('pregen_tts_audio_node', anonymous=True)
    

    ### TEST SCRIPT ###

    an = AudioNode(False)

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

        dir_path = '/home/slamr01/workspace/catkin_ws/src/core/src/core/tts/text'
        oclock_angles = ['9','10','11','12','1','2','3']
        distances = ['2','3']
        #distances = ['2','3','4','5','6','7','8']

        # generate obstacle announcements for distances within 1 feet
        for oclock in oclock_angles:
                
            text = f"{oclock} o'clock"
            audio_path = os.path.join(dir_path, f"{text.replace(' ', '_')}_TTSGoogle.mp3")
            if os.path.exists(audio_path):
                continue

            segment = AudioPhraseSegment()
            segment.element = text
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

        # generate obstacle announcements for distances at or beyond 2 feet
        for oclock in oclock_angles:
            for distance in distances:
                
                text = f"{oclock} o'clock at {distance} feet"
                audio_path = os.path.join(dir_path, f"{text.replace(' ', '_')}_TTSGoogle.mp3")
                if os.path.exists(audio_path):
                    continue

                segment = AudioPhraseSegment()
                segment.element = text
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
            
        # generate most common path distance announcements
        # also include one foot less than the threshold values since announcements while moving
        # may reduce the path distance before the announcement is processed
        path_distances = ['10','25','50','100']
        #path_distances = ['9','10','24','25','49','50','99','100']

        for distance in path_distances:

            text = f"Destination {distance} feet"
            audio_path = os.path.join(dir_path, f"{text.replace(' ', '_')}_TTSGoogle.mp3")
            if os.path.exists(audio_path):
                continue

            segment = AudioPhraseSegment()
            segment.element = text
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

        for distance in path_distances:

            text = f"Destination more than {distance} feet"
            audio_path = os.path.join(dir_path, f"{text.replace(' ', '_')}_TTSGoogle.mp3")
            if os.path.exists(audio_path):
                continue

            segment = AudioPhraseSegment()
            segment.element = text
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


    except KeyboardInterrupt:
        print("keyboard interrupt, shutting down")
        rospy.core.signal_shutdown('keyboard interrupt')
