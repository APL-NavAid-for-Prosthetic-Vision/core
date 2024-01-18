import os
import sys

src_file_dir: str = os.path.dirname(os.path.realpath(__file__))
core_nodes_dir = os.path.realpath(os.path.join(src_file_dir, '../nodes'))
sys.path.append(core_nodes_dir)                                  

from core.msg import AudioPhraseSegment
from core.AudioFeedback import AudioFeedback
from devices.audio_node import AudioNode


# main function
if __name__ == '__main__':
    
    feedback = AudioFeedback()
    node = AudioNode()

    clock_positions = [10,11,12,1,2]
    distances = range(1,16)

    segment = AudioPhraseSegment()
    segment.element_type = "text"
    segment.clip_end_seconds = feedback.split_text_clip_end_seconds
    segment.volume_adjust_db = 0

    for oclock_angle in clock_positions:
        for distance_ft in distances:
            segment.element = f"{oclock_angle} o'clock at {distance_ft} feet"
            node.create_sounddata_from_phrase_segment(segment)

    print("done")