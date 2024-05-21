#!/usr/bin/env python

# Python Imports
from time import time
import numpy as np
import math
from enum import Enum

import rospy

from core.msg import HapticPattern as HapticPatternMsg
from core.msg import HapticActuation as HapticActuationMsg
from core.AppCfg import AppCfg
from core import utility


class HapticMode(Enum):
    PATH = 1
    LANDMARK = 2

class HapticFeedback:
    """
    The class contains state information and processing routines used
    by CoreNode for haptic feedback.
    """    

    def __init__(self):

        # ROS parameters
        cfg = AppCfg()
        
        app_cfg = cfg.get_app_cfg()
        # dictionary of tactor indexes for functional keys
        #  {far_left, left, right, far_right, up, down}
        self.function_to_tactor_index = app_cfg['haptic']['function_to_tactor_index']

        user_cfg = cfg.get_user_cfg()
        self.horiz_fov = user_cfg['vision']["fov_width"]
        self.vert_fov = user_cfg['vision']["fov_height"]
        self.invert_y = user_cfg['haptic']["invert_y"]

        # Application parameters
        self.mode = HapticMode.PATH     # used externally
        self.enable_feedback = False     # used externally
        self.feedback_update_rate = 4   # used externally
        
        self.actuation_duration = 0.02
        
        # configure actuation intensities
        base_intensity = 127
        lr_factor = 0.75
        u_factor = 1.0
        d_factor = 1.0
        self.actuation_intensities = []
        for i in range(0,8):
            self.actuation_intensities.append(int(base_intensity))
        for str in ['far_left','left','right','far_right']:
            self.actuation_intensities[self.function_to_tactor_index[str]] = int(lr_factor * base_intensity)
        self.actuation_intensities[self.function_to_tactor_index['up']] = int(u_factor * base_intensity)
        self.actuation_intensities[self.function_to_tactor_index['down']] = int(d_factor * base_intensity)
        
        # Application state
        self.prev_time = time()

        # ROS publishers
        self.pubHapticFeedback = rospy.Publisher("/feedback/haptic", HapticPatternMsg, queue_size=1)


    def play_goal_pattern(self):
        haptic_pattern = HapticPatternMsg()
        haptic_pattern.actuations.extend([HapticActuationMsg(0, 0, 0.2, 63),
                                          HapticActuationMsg(0, 0.4, 0.6, 63), 
                                          HapticActuationMsg(1, 0, 0.2, 63),
                                          HapticActuationMsg(1, 0.4, 0.6, 63),
                                          HapticActuationMsg(2, 0, 0.2, 63),
                                          HapticActuationMsg(2, 0.4, 0.6, 63),
                                          HapticActuationMsg(3, 0, 0.2, 63),
                                          HapticActuationMsg(3, 0.4, 0.6, 63),
                                          HapticActuationMsg(4, 0, 0.2, 63),
                                          HapticActuationMsg(4, 0.4, 0.6, 63),
                                          HapticActuationMsg(5, 0, 0.2, 63),
                                          HapticActuationMsg(5, 0.4, 0.6, 63),
                                          HapticActuationMsg(6, 0, 0.2, 63),
                                          HapticActuationMsg(6, 0.4, 0.6, 63),
                                          HapticActuationMsg(7, 0, 0.2, 63),
                                          HapticActuationMsg(7, 0.4, 0.6, 63)])

        self.pubHapticFeedback.publish(haptic_pattern)


    def process_path(self, path, body_pos_map, body_look_dir):
        angle = self.get_horiz_path_angle(path, body_pos_map, body_look_dir, 0.6096)
        
        horiz_limits = [10, 45, 180]
        vert_limits = [self.vert_fov/2]
        self.play_directional_pattern(angle, 0, horiz_limits, vert_limits)


    def process_landmarks(self, body_look_dir, dirs_towards_landmarks): 

        if len(dirs_towards_landmarks) > 0:
            dir_towards_landmark = dirs_towards_landmarks[0]
            horiz_angle = utility.unit_vector_horiz_diff_deg(body_look_dir, dir_towards_landmark)
            vert_angle = utility.unit_vector_vert_diff_deg(body_look_dir, dir_towards_landmark)
            horiz_limits = [self.horiz_fov/2, 45, 180]
            vert_limits = [self.vert_fov/2]
            self.play_directional_pattern(horiz_angle, vert_angle, horiz_limits=horiz_limits, vert_limits=vert_limits)

   
    def play_directional_pattern(self, horiz_angle, vert_angle, horiz_limits, vert_limits):
        """
        Plays a haptic pattern based on look direction, horizontal, and vertical limits.

        horiz_limits: array [l1, l2, l3] 
            for abs(horiz_angle) in range:
                zone1: [0, l1] no buzz
                zone2: [l1, l2] buzz 1st-level offset
                zone3: [l2, inf] buzz 2nd-level offset
            
        vert_limits: array [l1]
            for abs(vert_angle) in range:
                zone1: [0, l1] no buzz
                zone2: [l1, inf] buzz 1st-level offset
        """
        patternMsg = HapticPatternMsg()
        
        if horiz_angle <= -horiz_limits[1] and horiz_angle > -horiz_limits[2]:
            tactor_idx = self.function_to_tactor_index['far_left']
            self.HapticPatternMsg_AppendActuation(patternMsg, tactor_idx, 0, self.actuation_duration, self.actuation_intensities[tactor_idx])
            #print("add pattern far-left")
        elif horiz_angle <= -horiz_limits[0] and horiz_angle > -horiz_limits[1]:
            tactor_idx = self.function_to_tactor_index['left']
            self.HapticPatternMsg_AppendActuation(patternMsg, tactor_idx, 0, self.actuation_duration, self.actuation_intensities[tactor_idx])
            #print("add pattern short-left")
        elif horiz_angle >= horiz_limits[0] and horiz_angle < horiz_limits[1]:
            tactor_idx = self.function_to_tactor_index['right']
            self.HapticPatternMsg_AppendActuation(patternMsg, tactor_idx, 0, self.actuation_duration, self.actuation_intensities[tactor_idx])
            #print("add pattern short-right")
        elif horiz_angle >= horiz_limits[1] and horiz_angle < horiz_limits[2]:
            tactor_idx = self.function_to_tactor_index['far_right']
            self.HapticPatternMsg_AppendActuation(patternMsg, tactor_idx, 0, self.actuation_duration, self.actuation_intensities[tactor_idx])
            #print("add pattern far-right")   
        elif horiz_angle < horiz_limits[0] and horiz_angle > -horiz_limits[0] and 'forward' in self.function_to_tactor_index:
            tactor_idx = self.function_to_tactor_index['forward']
            self.HapticPatternMsg_AppendActuation(patternMsg, tactor_idx, 0, self.actuation_duration/2, 127)

        if vert_angle >= vert_limits[0] and vert_angle < 180:
            if self.invert_y:
                tactor_idx = self.function_to_tactor_index['down']
                self.HapticPatternMsg_AppendActuation(patternMsg, tactor_idx, 0, self.actuation_duration, self.actuation_intensities[tactor_idx])
            else:
                tactor_idx = self.function_to_tactor_index['up']
                self.HapticPatternMsg_AppendActuation(patternMsg, tactor_idx, 0, self.actuation_duration, self.actuation_intensities[tactor_idx])
            #print("add pattern up")
        elif vert_angle <= -vert_limits[0] and vert_angle > -180:
            if self.invert_y:
                tactor_idx = self.function_to_tactor_index['up']
                self.HapticPatternMsg_AppendActuation(patternMsg, tactor_idx, 0, self.actuation_duration, self.actuation_intensities[tactor_idx])
            else:
                tactor_idx = self.function_to_tactor_index['down']
                self.HapticPatternMsg_AppendActuation(patternMsg, tactor_idx, 0, self.actuation_duration, self.actuation_intensities[tactor_idx])
            #print("add pattern down")

        self.pubHapticFeedback.publish(patternMsg)


    def get_horiz_path_angle(self, path, body_pos, body_look_dir, thresh):

        path_offset = path[:3, 1] - body_pos

        path_offset[2] = 0
        body_look_dir[2] = 0

        path_offset = path_offset/np.linalg.norm(path_offset)
        body_look_dir = body_look_dir/np.linalg.norm(body_look_dir)

        theta = np.degrees(np.arccos(np.dot(path_offset, body_look_dir)))
        cross = np.cross(path_offset, body_look_dir)

        if cross[2] < 0:
            theta = -theta
        
        #rospy.logerr(f"theta is {theta}")

        #from current location to 2nd node in path (path coordinates are given in local coordinates NOT WORLD)
        #print(path[:2, 0])

        # path_2nd_node = path[:2, 1]
        # path_pos_body = np.array([path_2nd_node[1] - body_pos[1], path_2nd_node[0] - body_pos[0]])
        # dy = body_look_dir[1] - path_pos_body[1]
        # dx = body_look_dir[0] - path_pos_body[0] 

        # rospy.logerr(path_2nd_node)
        # rospy.logerr(body_pos)
        
        # ang = int(math.atan2(dy, dx) * (180/np.pi))
        # rospy.logerr(f"current angle: {ang}")

        #from first node in path to 2nd node in path, this is the old way, new way is less prone to jumping
        # dx = path[0, 1] - path[0, 0]
        # dy = path[1, 1] - path[1, 0]
        # angle = int(math.atan2(dy, dx)/np.pi*180)
      
        #rospy.logerr(f"new angle: {ang}\nold angle: {angle}")

        return theta


    def HapticPatternMsg_AppendActuation(self, msg: HapticPatternMsg, tactorIndex, startTime, endTime, intensity):
        actuation = HapticActuationMsg()
        actuation.tactorIndex = tactorIndex
        actuation.startTime = startTime
        actuation.endTime = endTime
        actuation.intensity = intensity
        msg.actuations.append(actuation)