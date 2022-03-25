#!/usr/bin/env python

# Python Imports

import os
import sys
import numpy as np
import math


class ArgusLandmark:
    def __init__(self, implant_crop, horizontal_fov=20, vertical_fov=12, background_scaler=13):
        self.background_scaler = background_scaler
        self.horiz_fov = horizontal_fov
        self.vert_fov = vertical_fov
        self.implant_crop = implant_crop


    def process(self, body_look_dir, dirs_towards_landmarks):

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
        
        
        for pixel_loc in pixel_locations:
            image[pixel_loc[0], pixel_loc[1]] = 255
        

        return image
       

        

