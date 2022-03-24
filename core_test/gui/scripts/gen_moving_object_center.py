# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# python modules
import numpy as np
import pickle
import sys
import os
import random

# Parameters
def randval_2_randmov(randval):
    if (randval == 1):
        return [-1, -1]
    elif (randval == 2):
        return [-1, 0]
    elif (randval == 3):
        return [-1, 1]
    elif (randval == 4):
        return [0, -1]
    elif (randval == 5):
        return [0, 1]
    elif (randval == 6):
        return [1, -1]
    elif (randval == 7):
        return [1, 0]
    elif (randval == 8):
        return [1, 1]

def gen_moving_object_center(start_size=1, end_size=3, start_pose=[2,4], size_change_period=4, 
                             frequency=0.5, name="moving_object_center_1", border=1):
    
    # Generate frame sequence
    cnt = 0
    frame_seq = []
    frame = {}
    size = start_size
    pose = start_pose
    while (size != end_size or cnt % size_change_period != 0):

        # Change size
        if (cnt % size_change_period == 0 and cnt!=0):
            if size < end_size:
                size = size + 1
            else:
                size = size - 1

        # Generate random movement
        new_pose = [0, 0]
        while (new_pose[0] < border or new_pose[0] > 6-size-border or
               new_pose[1] < border or new_pose[1] > 10-size-border):
            randmov = randval_2_randmov(random.randint(1, 8))
            new_pose[0] = pose[0] + randmov[0]
            new_pose[1] = pose[1] + randmov[1]
        pose = new_pose

        # Set grid
        frame['frame_name'] = "frame" + str(cnt)
        frame['frame_grid'] = np.zeros((6, 10))
        frame['frame_grid'][pose[0]:pose[0]+size, pose[1]:pose[1]+size] = 31

        # Add frame
        frame_seq.append(frame.copy())

        # Increment counter
        cnt = cnt + 1

    # Create dictionary
    frseq = {}
    frseq["width"] = 10
    frseq["height"] = 6
    frseq["rot"] = 0.0
    frseq["freq"] = frequency
    frseq["frame_seq_name"] = name
    frseq["frame_seq"] = frame_seq
    frseq["num_frames_added"] = cnt - 1

    # Get filename to save to
    filename = name + ".frseq"

    # Create pickle file
    with open(filename, 'wb') as f:
        pickle.dump(frseq, f, protocol=pickle.HIGHEST_PROTOCOL)

    
if __name__ == "__main__":
    gen_moving_object_center()