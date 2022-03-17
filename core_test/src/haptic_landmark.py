#!/usr/bin/env python

# Python Imports

import os
import sys
from time import time
import numpy as np
import math
from math import atan2


src_dir = os.path.join(os.path.dirname(__file__), '../../../')
sys.path.insert(0, src_dir)

from haptic.HapticDevice import HapticDevice
from haptic.HapticPattern import HapticPattern


class HapticLandmark:
    def __init__(self, update_frequency=4):
        self.device = HapticDevice()
        print("HAPTIC DEVICE LAUNCHED")
        self.patterns = [HapticPattern(), HapticPattern(), HapticPattern(), HapticPattern(), HapticPattern(), HapticPattern(), HapticPattern()]
        
        self.patterns[0].addActuation(0, 0, 0.02, 127)
        self.patterns[1].addActuation(1, 0, 0.02, 127)
        self.patterns[2].addActuation(2, 0, 0.02, 127)
        self.patterns[3].addActuation(3, 0, 0.02, 127)
        self.patterns[4].addActuations([1, 2], [0, 0], [0.02, 0.02], [32, 32])
        self.patterns[5].addActuations([3, 6], [0, 0], [0.02, 0.02], [127, 127])
        self.patterns[6].addActuations([0, 6], [0, 0], [0.02, 0.02], [127, 127])

        self.frequency = update_frequency
        self.prev_time = time()
        
    def path_angle(self, path):

        # Get angle of path
        dx = path[0, 1] - path[0, 0]
        dy = path[1, 1] - path[1, 0]
        angle = int(atan2(dy, dx)/np.pi*180)

        return angle

    def play_pattern(self, angle):

        if angle >= 5 and angle < 45:
            self.patterns[2].playPattern(self.device)
            #print("played pattern short-right")
        elif angle >= 45 and angle < 150:
            self.patterns[3].playPattern(self.device)
            #print("played pattern far-right")
        elif angle >= 150:
            self.patterns[5].playPattern(self.device)
            #print("played pattern behind_right")
        elif angle <= -5 and angle > -45:
            self.patterns[1].playPattern(self.device)
            #print("played pattern short-left")
        elif angle <= -45 and angle > -150:
            self.patterns[0].playPattern(self.device) 
            #print("played pattern far-left")
        elif angle <= -150:
            self.patterns[6].playPattern(self.device)
            #print("played pattern behind left")

    def process_path(self, path):
        angle = -self.path_angle(path[0:2, :])
        self.play_pattern(angle)


    def process(self, body_look_dir, dirs_towards_landmarks):
        
        curr_time = time()
        if curr_time - self.prev_time < 1/self.frequency:
            return

        def angle_deg(u, v):
            angle = np.degrees(np.arctan2(u[1], u[0]) - np.arctan2(v[1], v[0]))
            if angle > 180:
                angle -= 360
            elif angle < -180:
                angle += 360
            return angle
               
        if len(dirs_towards_landmarks) > 0:
            dir_towards_landmark = dirs_towards_landmarks[0]
            angle = angle_deg(body_look_dir, dir_towards_landmark)
            self.play_pattern(angle)
        
        self.prev_time = curr_time
        return
