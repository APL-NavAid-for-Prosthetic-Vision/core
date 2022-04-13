#!/usr/bin/env python

# Python Imports

import rospy
import os
import sys
from time import time
import numpy as np
import math
from math import atan2
from core_test.msg import *


src_dir = os.path.join(os.path.dirname(__file__), '../../../')
sys.path.insert(0, src_dir)

from haptic.HapticDevice import HapticDevice
from haptic.HapticPattern import HapticPattern


class HapticLandmark:
    def __init__(self, update_frequency=6):
        
        
        rospy.init_node("haptic_landmark_node", anonymous=False)
        self.device = HapticDevice()
        self.status = True
        self.initialized = False
        self.invert_y = False
        self.actuation_duration = 0.02
        lr_factor = 0.75
        d_factor = 0.9
        u_factor = 1.0

        self.actuation_intensities = [
            int(127*lr_factor), # 0
            int(127*lr_factor), # 1
            int(127*lr_factor), # 2
            int(127*lr_factor), # 3
            int(127*d_factor), # 4
            int(127), # 5
            int(127*u_factor), # 6
            int(127)  # 7
        ]
        # self.patterns = {}
        # self.patterns['far_left'] = HapticPattern().addActuation(0, 0, self.actuation_duration, self.actuation_intensity)
        # self.patterns['left'] = HapticPattern().addActuation(1, 0, self.actuation_duration, self.actuation_intensity) 
        # self.patterns['right'] = HapticPattern().addActuation(2, 0, self.actuation_duration, self.actuation_intensity)
        # self.patterns['far_right'] = HapticPattern().addActuation(3, 0, self.actuation_duration, self.actuation_intensity)
        # self.patterns['up'] = HapticPattern().addActuation(4, 0, self.actuation_duration, self.actuation_intensity)
        # self.patterns['down'] = HapticPattern().addActuation(6, 0, self.actuation_duration, self.actuation_intensity)
        
        self.frequency = update_frequency
        self.prev_time = time()

        rospy.Subscriber("landmark_driver_node/haptic_driver_data", HapticDriverData, self.process)
        rospy.Subscriber("landmark_driver_node/haptic_settings", HapticSettings, self.update_settings)
        rospy.spin()
        
    def path_angle(self, path):

        # Get angle of path
        dx = path[0, 1] - path[0, 0]
        dy = path[1, 1] - path[1, 0]
        angle = int(atan2(dy, dx)/np.pi*180)

        return angle

    def play_pattern(self, horiz_angle, vert_angle):

        #tactor indexes 0:ll 1:l 2:r 3:rr 4:u 5:reserved 6:d 7:reserved

        pattern = HapticPattern()

        if horiz_angle <= -45 and horiz_angle > -180:
            pattern.addActuation(0, 0, self.actuation_duration, self.actuation_intensities[0])
            #print("add pattern far-left")
        elif horiz_angle <= -10 and horiz_angle > -45:
            pattern.addActuation(1, 0, self.actuation_duration, self.actuation_intensities[1])
            #print("add pattern short-left")
        elif horiz_angle >= 10 and horiz_angle < 45:
            pattern.addActuation(2, 0, self.actuation_duration, self.actuation_intensities[2])
            #print("add pattern short-right")
        elif horiz_angle >= 45 and horiz_angle < 180:
            pattern.addActuation(3, 0, self.actuation_duration, self.actuation_intensities[3])
            #print("add pattern far-right")        


        if vert_angle >= 6 and vert_angle < 180:
            if self.invert_y:
                pattern.addActuation(4, 0, self.actuation_duration, self.actuation_intensities[4])
            else:
                pattern.addActuation(6, 0, self.actuation_duration, self.actuation_intensities[6])
            #print("add pattern up")
        elif vert_angle <= -6 and vert_angle > -180:
            if self.invert_y:
                pattern.addActuation(6, 0, self.actuation_duration, self.actuation_intensities[6])
            else:
                pattern.addActuation(4, 0, self.actuation_duration, self.actuation_intensities[4])
            #print("add pattern down")

        pattern.playPattern(self.device)



    def process_path(self, path):
        if not self.device.initialized:
            self.device.connect_device()
            
        if self.device.initialized:
            angle = -self.path_angle(path[0:2, :])
            self.play_pattern(angle, 0)


    # def process(self, body_look_dir, dirs_towards_landmarks):
    def process(self, msg):
        
        if not self.status:
            return

        body_look_dir = msg.body_look_dir
        dirs_towards_landmarks = np.array(msg.dirs_towards_landmarks).reshape(-1, 3)
        
        if not self.device.initialized:
            self.device.connect_device()

        if not self.device.initialized:
            return

        curr_time = time()
        if curr_time - self.prev_time < 1/self.frequency:
            return

               
        if len(dirs_towards_landmarks) > 0:
            dir_towards_landmark = dirs_towards_landmarks[0]
            horiz_angle = self.angular_diff_horiz_deg(body_look_dir, dir_towards_landmark)
            vert_angle = self.angular_diff_vert_deg(body_look_dir, dir_towards_landmark)
            self.play_pattern(horiz_angle, vert_angle)
        
        self.prev_time = curr_time
        return
    
    def update_settings(self, msg):
        self.status = msg.status
        self.invert_y = msg.invert_y
        self.frequency = msg.frequency

    def angular_diff_horiz_deg(self, u, v):
        """
        Return the horizontal component of the angle between two input vectors
        u and v where a positive difference means that v is located counter-clockwise of u.

            return      horizontal angle [-180, +180] (degrees)
        """        
        # convert to spherical coordinates for x,y plane (azimuth) and subtract
        horiz_angle = np.degrees(np.arctan2(u[1], u[0]) - np.arctan2(v[1], v[0]))
        if horiz_angle > 180:
            horiz_angle -= 360
        elif horiz_angle < -180:
            horiz_angle += 360
        return horiz_angle


    def angular_diff_vert_deg(self, u, v):
        """
        Return the vertical component of the angle between two input vectors
        u and v where a positive difference means that v is above u.

            return      vertical angle [-180, +180] (degrees)
        """
        # compute the polar (vertical) angle of each vector in spherical coordinates
        # and subtract
        #  Note: the polar angle increases moving downward from the north pole
        u_theta = np.arccos(u[2] / math.sqrt(u[0]*u[0] + u[1]*u[1] + u[2]*u[2]))
        v_theta = np.arccos(v[2] / math.sqrt(v[0]*v[0] + v[1]*v[1] + v[2]*v[2]))
        vert_angle = np.degrees(u_theta - v_theta)
        #print("u_phi: {}, v_phi: {}, angle {}".format(u_phi, v_phi, angle))
        return vert_angle

if __name__ == "__main__":
    haptic_node = HapticLandmark()