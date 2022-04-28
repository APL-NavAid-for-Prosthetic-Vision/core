#!/usr/bin/env python

# Python Imports
import numpy as np
import math
import time

import rospy
from cv_bridge import CvBridge
from sensor_msgs.msg import Image

from core.get_cfg import *
from core.Implant import Implant


class VisualFeedback:

    def __init__(self):
        
        self.cv_bridge = CvBridge()

        user_cfg = get_user_cfg()
        caminfo = get_caminfo()
        self.implant = Implant(user_cfg, caminfo) 

        self.horiz_fov = user_cfg.fov_w
        self.vert_fov = user_cfg.fov_h

        self.background_intensity = 13
        self.visual_intensity = 255
        self.landmark_size = 1
        self.blink_enabled = False
        self.blink_rate = 1.0

        self.blink_state = True
        self.blink_time = time.time()
        
        # ROS Publishers
        self.pubVisualFeedback = rospy.Publisher("/feedback/visual", Image)


    def process_landmarks(self, body_look_dir, dirs_towards_landmarks):
        
        if self.blink_enabled and self.blink_rate > 0:
            if time.time() - self.blink_time > 1 / (2*self.blink_rate):
                self.blink_state = not self.blink_state
                self.blink_time = time.time()
        else:
            self.blink_state = True

        # compute pixel locations for landmarks within the FOV        
        pixel_locations = []
        half_horiz_fov = self.horiz_fov / 2.0
        half_vert_fov = self.vert_fov / 2.0        
        for landmark_direction in dirs_towards_landmarks:

            angle_horiz = self.unit_vector_diff_horiz_deg(body_look_dir, landmark_direction)
            angle_vert = self.unit_vector_diff_vert_deg(body_look_dir, landmark_direction)
            angle_norm_horiz = angle_horiz / half_horiz_fov
            angle_norm_vert = angle_vert / half_vert_fov

            if angle_norm_horiz > -1 and angle_norm_horiz < 1 and angle_norm_vert > -1 and angle_norm_vert < 1:          
                landmark_pixel_x = math.floor(self.implant.implant_w/2 + (self.implant.implant_w/2 * angle_norm_horiz))
                landmark_pixel_y = math.floor(self.implant.implant_h/2 - (self.implant.implant_h/2 * angle_norm_vert))

                landmark_pixel_x = min(landmark_pixel_x, self.implant.implant_w - 1)
                landmark_pixel_x = max(landmark_pixel_x, 0)
                landmark_pixel_y = min(landmark_pixel_y, self.implant.implant_h - 1)
                landmark_pixel_y = max(landmark_pixel_y, 0)            
                pixel_locations.append((landmark_pixel_y, landmark_pixel_x))
        
        # generate blank image with background intensity 
        image = np.ones((self.implant.implant_h, self.implant.implant_w), dtype=np.uint8) * self.background_intensity
        
        # add landmarks to image
        if self.blink_state:
            for pixel_loc in pixel_locations:
                if self.landmark_size == 1:
                    image[pixel_loc[0], pixel_loc[1]] = self.visual_intensity
                elif self.landmark_size == 2:
                    for i in range(pixel_loc[0], pixel_loc[0] + 2):
                        for j in range(pixel_loc[1], pixel_loc[1] + 2):
                            if i < image.shape[0] and i >= 0 and j < image.shape[1] and j >= 0:
                                image[i, j] = self.visual_intensity
                elif self.landmark_size == 3:
                    for i in range(pixel_loc[0] - 1, pixel_loc[0] + 2):
                        for j in range(pixel_loc[1] - 1, pixel_loc[1] + 2):
                            if i < image.shape[0] and i >= 0 and j < image.shape[1] and j >= 0:
                                image[i, j] = self.visual_intensity
                else:
                    rospy.logerr(f"VisualFeedback: unsupported landmark size {self.landmark_size}")
                    return
        
        # publish image
        image_msg = self.cv_bridge.cv2_to_imgmsg(image, encoding="passthrough")
        self.pubVisualFeedback.publish(image_msg)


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
