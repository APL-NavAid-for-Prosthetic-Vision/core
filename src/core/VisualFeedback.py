#!/usr/bin/env python

# Python Imports
import numpy as np
import math
import time
from enum import Enum

import rospy
from cv_bridge import CvBridge
from sensor_msgs.msg import Image

from core.get_cfg import *
from core.Implant import Implant
from core.utility import *
from core.VisualProcessing import VisualProcessing
from core.VisualProcessing_Argus import VisualProcessing_Argus


class VisualMode(Enum):
    TARGET_LANDMARK = 1
    ARGUS_FILTER = 2
    OBSTACLE_FILTER = 3

class VisualFeedback:
    """
    The class contains state information and processing routines used
    by CoreNode for visual feedback.
    """

    def __init__(self):
        
        self.cv_bridge = CvBridge()
        self.implant = Implant()
        self.argus_pipeline = VisualProcessing_Argus()
        self.visual_pipeline = VisualProcessing()

        # ROS parameters
        user_cfg = get_user_cfg()
        self.horiz_fov = user_cfg['implant']["fov_w"]
        self.vert_fov = user_cfg['implant']["fov_h"]

        # feedback parameters
        #
        #  Note: There is no update rate on visual feedback which should
        #        be sent immediately to prevent adding visual latency on
        #        top of the Argus device's already limited visual update rate.
        #
        #        In order to simulate the limited visual update rate of the Argus
        #        when using the VR headset, a visual update rate may be added
        #        to the node running the VR headset, which will not impact the
        #        feedback rate when using the Argus device.
        #
        self.mode = VisualMode.TARGET_LANDMARK
        self.enable_feedback = True
        self.override_feedback = False
        self.blink_enabled = False

        self.feedback_update_rate = 12
        self.foreground_intensity = 255
        self.background_intensity = 13
        self.landmark_size = 1
        self.blink_rate = 0.0
        
        # state parameters
        self.blink_state = True
        self.blink_time = time.time()
        
        # ROS Publishers
        self.pubVisualFeedback = rospy.Publisher("/feedback/visual", Image, queue_size=1)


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

            angle_horiz = unit_vector_horiz_diff_deg(body_look_dir, landmark_direction)
            angle_vert = unit_vector_vert_diff_deg(body_look_dir, landmark_direction)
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
                    image[pixel_loc[0], pixel_loc[1]] = self.foreground_intensity
                elif self.landmark_size == 2:
                    for i in range(pixel_loc[0], pixel_loc[0] + 2):
                        for j in range(pixel_loc[1], pixel_loc[1] + 2):
                            if i < image.shape[0] and i >= 0 and j < image.shape[1] and j >= 0:
                                image[i, j] = self.foreground_intensity
                elif self.landmark_size == 3:
                    for i in range(pixel_loc[0] - 1, pixel_loc[0] + 2):
                        for j in range(pixel_loc[1] - 1, pixel_loc[1] + 2):
                            if i < image.shape[0] and i >= 0 and j < image.shape[1] and j >= 0:
                                image[i, j] = self.foreground_intensity
                else:
                    rospy.logerr(f"VisualFeedback: unsupported landmark size {self.landmark_size}")
                    return
        
        # publish image
        image_msg = self.cv_bridge.cv2_to_imgmsg(image, encoding="passthrough")
        self.pubVisualFeedback.publish(image_msg)

    
    def process_argus_filter(self, img):
        """
        Process a full-resolution input image through the pipeline for the Argus system
        and publish the 10x6 stimulation image
        """
        # process the Argus vision pipeline
        stim_img = self.argus_pipeline.RunVisionPipeline(img)

        # publish image
        image_msg = self.cv_bridge.cv2_to_imgmsg(stim_img, encoding="passthrough")
        self.pubVisualFeedback.publish(image_msg)


    def process_obstacle_filter(self, depth_img, rgb_img, semanticImg, semanticMap):
        """
        Process a full-resolution input image through the obstacle filter pipeline
        and publish the 10x6 stimulation image
        """

        # compute gray scale image
        gray_img = cv2.cvtColor(rgb_img, cv2.COLOR_BGR2GRAY)

        # process obstacle filter
        img, objects = self.visual_pipeline.compute_obstacles(depth_img, gray_img, semanticImg, semanticMap)

        # publish image
        image_msg = self.cv_bridge.cv2_to_imgmsg(img, encoding="passthrough")
        self.pubVisualFeedback.publish(image_msg)
