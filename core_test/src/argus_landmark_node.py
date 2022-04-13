#!/usr/bin/env python

# Python Imports

import os
import sys
import numpy as np
import math
import time
import rospy
from cv_bridge import CvBridge
from sensor_msgs.msg import Image
from core_test.msg import ArgusDriverData, ArgusSettings

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../core_feedback/core_feedback/src'))
from processing.ImplantCrop import ImplantCrop
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../core_feedback/core_feedback_ros/cfg/load'))
from implant_crop_cfg import implant_crop_cfg

class ArgusLandmark:
    def __init__(self, horizontal_fov=20, vertical_fov=12, background_scaler=13, visual_intensity=255, visual_size='1x1', blink_rate = 0):
        
        cfg = implant_crop_cfg()
        

        rospy.init_node("argus_landmark_node", anonymous=False)
        self.status = True
        self.background_scaler = background_scaler
        self.horiz_fov = horizontal_fov
        self.vert_fov = vertical_fov
        self.visual_intensity = visual_intensity
        self.implant_crop = ImplantCrop(cfg) 
        self.visual_size = visual_size
        self.blink_rate = blink_rate
        self.blink_on = True

        self.current_time = time.time()
        
        self.cv_bridge = CvBridge()

        rospy.Subscriber("landmark_driver_node/argus_driver_data", ArgusDriverData, self.process)
        rospy.Subscriber("landmark_driver_node/argus_settings", ArgusSettings, self.update_settings)
        
        self.visual_publisher = rospy.Publisher("/user_feedback_node/visual", Image)
        rospy.spin()

    # def process(self, body_look_dir, dirs_towards_landmarks):
    def process(self, msg):
        
        if not self.status:
            return
            
        body_look_dir = msg.body_look_dir
        dirs_towards_landmarks = np.array(msg.dirs_towards_landmarks).reshape(-1, 3)
        
        #do some processing here
        if self.blink_rate > 0:
            if time.time() - self.current_time > 1/self.blink_rate:
                self.blink_on = not self.blink_on
                self.current_time = time.time()
        else:
            self.blink_on = True

        def angle_deg_horiz(u, v):
            # convert to spherical coordinates for x,y plane (azimuth) and subtract
            angle = np.degrees(np.arctan2(u[1], u[0]) - np.arctan2(v[1], v[0]))
            if angle > 180:
                angle -= 360
            elif angle < -180:
                angle += 360
            return angle

        def angle_deg_vert(u, v):
            """
            Provides the vertical angle from u to v where positive angles
            mean v is above u
            """
            # convert to spherical coordinates for vertical angle and subtract
            #  Note: phi increases measured down from the vertical pole
            u_phi = np.arccos(u[2] / math.sqrt(u[0]*u[0] + u[1]*u[1] + u[2]*u[2]))
            v_phi = np.arccos(v[2] / math.sqrt(v[0]*v[0] + v[1]*v[1] + v[2]*v[2]))
            angle = np.degrees(u_phi - v_phi)
            #print("u_phi: {}, v_phi: {}, angle {}".format(u_phi, v_phi, angle))
            return angle
        
        pixel_locations = []
        for landmark_direction in dirs_towards_landmarks:
            angle_horiz = angle_deg_horiz(body_look_dir, landmark_direction)
            angle_vert = angle_deg_vert(body_look_dir, landmark_direction)

           
            # pixel disappears if landmark falls outside the FOV
            half_horiz_fov = self.horiz_fov / 2.0
            half_vert_fov = self.vert_fov / 2.0
            
            angle_norm_horiz = angle_horiz / half_horiz_fov
            angle_norm_vert = angle_vert / half_vert_fov

            if angle_norm_horiz > -1 and angle_norm_horiz < 1 and angle_norm_vert > -1 and angle_norm_vert < 1:          
                landmark_pixel_x = math.floor(self.implant_crop.implant_w/2 + (self.implant_crop.implant_w/2 * angle_norm_horiz))
                landmark_pixel_y = math.floor(self.implant_crop.implant_h/2 - (self.implant_crop.implant_h/2 * angle_norm_vert))

                landmark_pixel_x = min(landmark_pixel_x, self.implant_crop.implant_w - 1)
                landmark_pixel_x = max(landmark_pixel_x, 0)
                landmark_pixel_y = min(landmark_pixel_y, self.implant_crop.implant_h - 1)
                landmark_pixel_y = max(landmark_pixel_y, 0)            
                pixel_locations.append((landmark_pixel_y, landmark_pixel_x))

            # # this always places landmark within FOV and holds it at edge of FOV
            # # if landmark falls outside the FOV
            # half_horiz_fov = self.horiz_fov / 2.0
            # half_vert_fov = self.vert_fov / 2.0
            # angle_norm_horiz = angle_horiz / half_horiz_fov
            # angle_norm_horiz = min(angle_norm_horiz, 1) if angle_norm_horiz > 0 else max(angle_norm_horiz, -1)
            # angle_norm_vert = angle_vert / half_vert_fov
            # angle_norm_vert = min(angle_norm_vert, 1) if angle_norm_vert > 0 else max(angle_norm_vert, -1)
            # landmark_pixel_x = math.floor(self.implant_crop.implant_w/2 + (self.implant_crop.implant_w/2 * angle_norm_horiz))
            # landmark_pixel_y = math.floor(self.implant_crop.implant_h/2 - (self.implant_crop.implant_h/2 * angle_norm_vert))            
            # landmark_pixel_x = min(landmark_pixel_x, self.implant_crop.implant_w - 1)
            # landmark_pixel_x = max(landmark_pixel_x, 0)
            # landmark_pixel_y = min(landmark_pixel_y, self.implant_crop.implant_h - 1)
            # landmark_pixel_y = max(landmark_pixel_y, 0)            
            # pixel_locations.append((landmark_pixel_y, landmark_pixel_x))
        
        #generating blank image with background scaler value 
        image = np.ones((self.implant_crop.implant_h, 
                          self.implant_crop.implant_w), dtype=np.uint8) * self.background_scaler
        
        if self.blink_on:
            for pixel_loc in pixel_locations:
                if self.visual_size == '1x1':
                    image[pixel_loc[0], pixel_loc[1]] = self.visual_intensity
                elif self.visual_size == '2x2':
                    for i in range(pixel_loc[0], pixel_loc[0] + 2):
                        for j in range(pixel_loc[1], pixel_loc[1] + 2):
                            if i < image.shape[0] and i >= 0 and j < image.shape[1] and j >= 0:
                                image[i, j] = self.visual_intensity
                elif self.visual_size == '3x3':
                    for i in range(pixel_loc[0] - 1, pixel_loc[0] + 2):
                        for j in range(pixel_loc[1] - 1, pixel_loc[1] + 2):
                            if i < image.shape[0] and i >= 0 and j < image.shape[1] and j >= 0:
                                image[i, j] = self.visual_intensity
        
        visual_msg = self.cv_bridge.cv2_to_imgmsg(image, encoding="passthrough")
        self.visual_publisher.publish(visual_msg)

    def update_settings(self, msg):
        self.status = msg.status
        self.horiz_fov = msg.horiz_fov
        self.vert_fov = msg.vert_fov
        self.visual_intensity = msg.visual_intensity
        self.background_scaler = msg.visual_background
        self.visual_size = msg.visual_size
        self.blink_rate = msg.blink_rate

if __name__ == "__main__":
    argus_node = ArgusLandmark()


        

