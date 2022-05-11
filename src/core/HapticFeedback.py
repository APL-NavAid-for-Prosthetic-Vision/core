#!/usr/bin/env python

# Python Imports
from time import time
import numpy as np
import math
from math import atan2

import rospy

from core.msg import HapticPattern as HapticPatternMsg
from core.msg import HapticActuation as HapticActuationMsg
from core.get_cfg import *
from core.Implant import Implant

class HapticFeedback:

    def __init__(self):

        #user_cfg = get_user_cfg()

        self.implant = Implant()
        self.horiz_fov = self.implant.implant_fov_w
        self.vert_fov = self.implant.implant_fov_h

        self.invert_y = False
        self.actuation_duration = 0.02
        
        # define actuation indexes
        #tactor indexes 0:ll 1:l 2:r 3:rr 4:u 5:reserved 6:d 7:reserved
        self.tactor_indexes = {}
        self.tactor_indexes['ll'] = 0
        self.tactor_indexes['l'] = 1
        self.tactor_indexes['r'] = 2
        self.tactor_indexes['rr'] = 3
        self.tactor_indexes['u'] = 4
        self.tactor_indexes['d'] = 6
        # configure actuation intensities
        base_intensity = 127
        lr_factor = 0.75
        u_factor = 1.0
        d_factor = 0.9

        self.actuation_intensities = []

        for i in range(0,8):
            self.actuation_intensities.append(int(base_intensity))

        for str in ['ll','l','r','rr']:
            self.actuation_intensities[self.tactor_indexes[str]] = int(lr_factor * base_intensity)
        self.actuation_intensities[self.tactor_indexes['u']] = int(u_factor * base_intensity)
        self.actuation_intensities[self.tactor_indexes['d']] = int(d_factor * base_intensity)
        
        self.prev_time = time()

        # ROS publishers
        self.pubHapticFeedback = rospy.Publisher("/feedback/haptic", HapticPatternMsg)


    def process_path(self, path):

        print(path)
        angle = -self.get_horiz_path_angle(path)
        self.play_directional_pattern(angle, 0)


    def process_landmarks(self, body_look_dir, dirs_towards_landmarks):

        if len(dirs_towards_landmarks) > 0:
            dir_towards_landmark = dirs_towards_landmarks[0]
            horiz_angle = self.unit_vector_diff_horiz_deg(body_look_dir, dir_towards_landmark)
            vert_angle = self.unit_vector_diff_vert_deg(body_look_dir, dir_towards_landmark)
            self.play_directional_pattern(horiz_angle, vert_angle)


    def play_directional_pattern(self, horiz_angle, vert_angle):

        patternMsg = HapticPatternMsg()
            
        if horiz_angle <= -45 and horiz_angle > -180:
            tactor_idx = self.tactor_indexes['ll']
            self.HapticPatternMsg_AppendActuation(patternMsg, tactor_idx, 0, self.actuation_duration, self.actuation_intensities[tactor_idx])
            #print("add pattern far-left")
        elif horiz_angle <= -self.horiz_fov/2 and horiz_angle > -45:
            tactor_idx = self.tactor_indexes['l']
            self.HapticPatternMsg_AppendActuation(patternMsg, tactor_idx, 0, self.actuation_duration, self.actuation_intensities[tactor_idx])
            #print("add pattern short-left")
        elif horiz_angle >= self.horiz_fov/2 and horiz_angle < 45:
            tactor_idx = self.tactor_indexes['r']
            self.HapticPatternMsg_AppendActuation(patternMsg, tactor_idx, 0, self.actuation_duration, self.actuation_intensities[tactor_idx])
            #print("add pattern short-right")
        elif horiz_angle >= 45 and horiz_angle < 180:
            tactor_idx = self.tactor_indexes['rr']
            self.HapticPatternMsg_AppendActuation(patternMsg, tactor_idx, 0, self.actuation_duration, self.actuation_intensities[tactor_idx])
            #print("add pattern far-right")        

        if vert_angle >= self.vert_fov/2 and vert_angle < 180:
            if self.invert_y:
                tactor_idx = self.tactor_indexes['d']
                self.HapticPatternMsg_AppendActuation(patternMsg, tactor_idx, 0, self.actuation_duration, self.actuation_intensities[tactor_idx])
            else:
                tactor_idx = self.tactor_indexes['u']
                self.HapticPatternMsg_AppendActuation(patternMsg, tactor_idx, 0, self.actuation_duration, self.actuation_intensities[tactor_idx])
            #print("add pattern up")
        elif vert_angle <= -self.vert_fov/2 and vert_angle > -180:
            if self.invert_y:
                tactor_idx = self.tactor_indexes['u']
                self.HapticPatternMsg_AppendActuation(patternMsg, tactor_idx, 0, self.actuation_duration, self.actuation_intensities[tactor_idx])
            else:
                tactor_idx = self.tactor_indexes['d']
                self.HapticPatternMsg_AppendActuation(patternMsg, tactor_idx, 0, self.actuation_duration, self.actuation_intensities[tactor_idx])
            #print("add pattern down")

        self.pubHapticFeedback.publish(patternMsg)


    def get_horiz_path_angle(self, path):

        # Get angle of path
        dx = path[0, 1] - path[0, 0]
        dy = path[1, 1] - path[1, 0]
        angle = int(atan2(dy, dx)/np.pi*180)
        return angle


    def unit_vector_diff_horiz_deg(self, u, v):
        """
        Return the horizontal component of the angle between two unit vectors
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


    def unit_vector_diff_vert_deg(self, u, v):
        """
        Return the vertical component of the angle between two unit vectors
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


    def HapticPatternMsg_AppendActuation(self, msg: HapticPatternMsg, tactorIndex, startTime, endTime, intensity):
        actuation = HapticActuationMsg()
        actuation.tactorIndex = tactorIndex
        actuation.startTime = startTime
        actuation.endTime = endTime
        actuation.intensity = intensity
        msg.actuations.append(actuation)
