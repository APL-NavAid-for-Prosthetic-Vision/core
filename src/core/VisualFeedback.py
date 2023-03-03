#!/usr/bin/env python

# Python Imports
from cmath import pi
import numpy as np
import math
import time
from enum import Enum
import cv2

import copy

import rospy
from cv_bridge import CvBridge
from sensor_msgs.msg import Image
from geometry_msgs.msg import Quaternion
from rtabmap_ros.msg import ObstacleData
from tf import transformations

from core.AppCfg import AppCfg
from core.Implant import Implant
from core import utility
from core.VisualProcessing import VisualProcessing
from core.VisualProcessing_Argus import VisualProcessing_Argus


##############################################################
#                                                            #
#              Landmark scaling: fixed vs dynamic            #
#                                                            #
##############################################################
class VisualMode(Enum):
    ARGUS = 1
    MAP_OBSTACLE = 2
    DEPTH = 3
    PASSTHROUGH = 4
    NONE = 5

class VisualFeedback:
    """
    The class contains state information and processing routines used
    by CoreNode for visual feedback.
    """

    def __init__(self):
        
        self.cv_bridge = CvBridge()
        self.implant = Implant()
        self.argus_pipeline = VisualProcessing_Argus()
        self.visual_processing = VisualProcessing()

        # ROS parameters
        app_cfg = AppCfg()

        userinfo = app_cfg.get_user_cfg()
        self.implant_horiz_fov = userinfo['implant']["fov_w"]
        self.implant_vert_fov = userinfo['implant']["fov_h"]

        self.caminfo = app_cfg.get_cam_cfg()
        self.fx = self.caminfo.K[0]
        self.fy = self.caminfo.K[4]
        self.cx = self.caminfo.K[2]
        self.cy = self.caminfo.K[5]

        # settings
        # visual feedback parameters
        #
        #  Note: There is no update rate on visual feedback since this should
        #        be processed immediately to prevent adding visual latency on
        #        top of the Argus device's already limited visual update rate.
        #
        #        In order to simulate the limited visual update rate of the Argus
        #        when using the VR headset, a visual update rate may be added
        #        to the node running the VR headset if desired, which will not impact 
        #        the feedback rate when using the Argus device.
        #
        self.mode = VisualMode.DEPTH
        self.enable_feedback = True
        self.enable_override = False
        self.foreground_intensity = 255
        self.background_intensity = 13
        self.max_depth = 5.0    # meters
        self.depth_filter_invert = False
        # landmarks
        self.landmark_size = 1
        self.landmark_scaling = 'Fixed' #one of {'Fixed', 'Dynamic'}
        self.landmark_blink_enable = False
        self.landmark_blink_rate = 1.0
        # nav goals
        self.goal_size = 1
        self.goal_scaling = 'Fixed' #one of {'Fixed', 'Dynamic'}
        self.goal_blink_enable = False
        self.goal_blink_rate = 1.0
        self.goal_visible_outside_fov = True
        self.goal_size_outside_fov = 2

        # state
        # landmarks
        self.landmark_blink_state = True
        self.landmark_blink_time = time.time()
        # nav goals
        self.goal_blink_state = True
        self.goal_blink_time = time.time()
        
        # ROS Publishers
        self.pubVisualFeedback = rospy.Publisher("/feedback/visual", Image, queue_size=1)
        self.pub_visual_feedback_count = 0
        # debug
        self.pubDebugObstacleImg1 = rospy.Publisher("/core_debug/obstacle_image1", Image, queue_size=1)
        self.pub_debug_obstacle_img1_count = 0
        #self.pubDebugObstacleImgCorrection = rospy.Publisher("/core_debug/obstacle_image_orig", Image, queue_size=1)

    def setEnableFeedback(self, state):
        self.enable_feedback = state
        if not self.enable_feedback:
            # clear visual feedback if disabled
            img = np.zeros([self.implant.implant_h, self.implant.implant_w], np.uint8)
            self.publishVisualFeedback(img, rospy.get_rostime())


    def sendVisualFeedback(self, img, stamp=None):
        if self.enable_feedback and not self.enable_override:
            self.publishVisualFeedback(img, stamp)


    def publishVisualFeedback(self, img, stamp=None):            
        """
        Publish image to visual feedback topic
        """
        self.pub_visual_feedback_count += 1
        msg = self.cv_bridge.cv2_to_imgmsg(img, encoding="passthrough")
        msg.header.seq = self.pub_visual_feedback_count
        if stamp:
            msg.header.stamp = stamp
        self.pubVisualFeedback.publish(msg)


    def publishDebugObstacleImg1(self, img, stamp=None):
        """
        Publish image to obstacle debug topic if any subscribers exist
        """
        if self.pubDebugObstacleImg1.get_num_connections() > 0:
            self.pub_debug_obstacle_img1_count += 1
            msg = self.cv_bridge.cv2_to_imgmsg(img, encoding="passthrough")
            msg.header.seq = self.pub_debug_obstacle_img1_count
            if stamp:
                msg.header.stamp = stamp
            self.pubDebugObstacleImg1.publish(msg)


    def overlay_nav_goal(self, image, body_look_dir, dir_towards_goal, goal_distance, goal_shape='Point'):
        
        # --- TODO REMOVE ________________________________________
        # # blink state
        # if self.goal_blink_enable and self.goal_blink_rate > 0:
        #     if time.time() - self.goal_blink_time > 1 / (2*self.goal_blink_rate):
        #         self.goal_blink_state = not self.goal_blink_state
        #         self.goal_blink_time = time.time()
        #     show_goal = self.goal_blink_state
        # else:
        #     show_goal = True

        # moved below
        # if not show_goal:
        #     return
        # --- REMOVE END________________________________________

        # compute pixel location of goal within the FOV
        half_horiz_fov = self.implant_horiz_fov / 2.0
        half_vert_fov = self.implant_vert_fov / 2.0
        # compute angular offset of goal from center of FOV
        angle_horiz = utility.unit_vector_horiz_diff_deg(body_look_dir, dir_towards_goal)
        angle_vert = utility.unit_vector_vert_diff_deg(body_look_dir, dir_towards_goal)

        # --- TODO REMOVE ________________________________________
        # skip visualization if goal is outside the camera's view
        # unless the mode goal_visible_outside_fov is enable
        # if abs(angle_horiz) > 90.0:
        #     print("angle_horiz 90")
        #     if self.goal_visible_outside_fov:
        #         print("goal_visible_outside_fov True")
        #         goal_outside_fov = True
        #     else:
        #         return
        # --- REMOVE END________________________________________

        # convert angular offset to pixel offset from FOV origin
        # use a linear angular <-> pixel offset relationship across FOV
        #  Note: the conversion from angular offset to pixel offset is linear
        #        since we are doing this converion for a rectified pixel space
        #        (i.e., shifting by one pixel produces the same angular shift across
        #         the entire image, which requires rectification and would not hold
        #         for an unrectified pin-hole camera model)
        angle_norm_horiz = angle_horiz / half_horiz_fov
        angle_norm_vert = angle_vert / half_vert_fov
        goal_pixel_x = round(self.implant.implant_w/2 + (self.implant.implant_w/2 * angle_norm_horiz))
        goal_pixel_y = round(self.implant.implant_h/2 - (self.implant.implant_h/2 * angle_norm_vert))

        goal_outside_fov = False
        # skip visualization if goal is outside the camera's view
        if goal_pixel_x > image.shape[1] or goal_pixel_x < 0:
            if self.goal_visible_outside_fov:
                goal_outside_fov = True
            else:
                return
            
        # blink state
        #  goal outside FOV will always be displayed in a blinking state
        if (goal_outside_fov or self.goal_blink_enable) and self.goal_blink_rate > 0:
            if time.time() - self.goal_blink_time > 1 / (2*self.goal_blink_rate):
                self.goal_blink_state = not self.goal_blink_state
                self.goal_blink_time = time.time()
            show_goal = self.goal_blink_state
        else:
            show_goal = True

        if not show_goal:
            return

        # goal is overlay on the image
        #    when goal is outside FOV range, It can overlayed on the image on the right or left extremety of image,
        #    to indicate the angular direction where the goal lies
        if not goal_outside_fov:
            # --- TODO REMOVE ________________________________________
            # convert angular offset to pixel offset from FOV origin
            # use a linear angular <-> pixel offset relationship across FOV
            #  Note: the conversion from angular offset to pixel offset is linear
            #        since we are doing this converion for a rectified pixel space
            #        (i.e., shifting by one pixel produces the same angular shift across
            #         the entire image, which requires rectification and would not hold
            #         for an unrectified pin-hole camera model)
            # angle_norm_horiz = angle_horiz / half_horiz_fov
            # angle_norm_vert = angle_vert / half_vert_fov
            # goal_pixel_x = round(self.implant.implant_w/2 + (self.implant.implant_w/2 * angle_norm_horiz))
            # goal_pixel_y = round(self.implant.implant_h/2 - (self.implant.implant_h/2 * angle_norm_vert))
            # --- REMOVE END________________________________________
        
            # TODO: WHAT IS THIS ??  
            # ----
            # generate blank image with background intensity 
            #image = np.ones((self.implant.implant_h, self.implant.implant_w), dtype=np.uint8) * self.background_intensity
            # ----

            # goal size (units: implant pixels)
            if self.goal_scaling == 'Fixed':
                goal_size = self.goal_size
            elif self.goal_scaling == 'Dynamic':
                # calculate projected goal size based on distance to goal
                goal_extent_theta = 2 * np.degrees(np.arctan(0.2195/(2*goal_distance)))
                goal_size = (goal_extent_theta / self.implant_horiz_fov) * self.implant.implant_w
            
            goal_size = max(1,goal_size)    # don't allow zero size
            
            # goal shape
            if goal_shape == 'Point': 
                # compute goal extent
                goal_half_size = goal_size / 2.0
                x1 = math.ceil(goal_pixel_x - goal_half_size)
                x2 = x1 + goal_size
                y1 = math.ceil(goal_pixel_y - goal_half_size)
                y2 = y1 + goal_size
            
                # TODO: WHAT IS THIS ??? 
                #--------
                # python round is screwed up!! :(((((
                # x2 = round(pixel_loc[1] + goal_half_size)
                # y2 = round(pixel_loc[0] + goal_half_size)
                # ---------------

                # check if any part of goal extent overlaps the FOV
                if (x1 <= self.implant.implant_w-1 and x2 >= 0 and y1 <= self.implant.implant_h-1 and y2 >= 0):
                    # limit extent to portion within FOV
                    x1 = int(max(0,x1))
                    x2 = int(min(self.implant.implant_w,x2))
                    y1 = int(max(0,y1))
                    y2 = int(min(self.implant.implant_h,y2))

                # draw goal in FOV
                image[y1:y2, x1:x2] = self.foreground_intensity

            elif goal_shape == 'Pillar':
                # compute goal extent
                goal_half_size = goal_size / 2.0
                x1 = math.ceil(goal_pixel_x - goal_half_size)
                x2 = x1 + goal_size

                # check if any part of goal extent overlaps the FOV
                if (x1 <= self.implant.implant_w-1 and x2 >= 0):
                    # limit extent to portion within FOV
                    x1 = int(max(0,x1))
                    x2 = int(min(self.implant.implant_w,x2))

                    # TODO: only draw portion of pillar above ground
                    # draw goal in FOV
                    image[:, x1:x2] = self.foreground_intensity

            else:
                rospy.logwarn("Unrecognized goal type, goal cannot be drawn")
                
        else:
            # when goal outside FOV range is overlay at the extremety of the image as pilar
            # angle_horiz sign direction {positive -> right side ; negative -> left side}
            
            # determine pixel location on x-axis of the camera's (limited by image size)
            if angle_horiz > 0:
                # right side
                goal_pixel_x = image.shape[1] - 1
            else:
                # left side
                goal_pixel_x = 0
            
            goal_size = self.goal_size_outside_fov
            goal_size = max(1,goal_size)    # don't allow zero size

            # compute goal extent
            goal_half_size = goal_size / 2.0
            if goal_pixel_x - goal_half_size < 0:
                x1 = 0
            else:
                x1 = math.ceil(goal_pixel_x - goal_half_size) 
            x2 = x1 + goal_size

            # check if any part of goal extent overlaps the FOV
            if (x1 <= self.implant.implant_w-1 and x2 >= 0):
                # limit extent to portion within FOV
                x1 = int(max(0,x1))
                x2 = int(min(self.implant.implant_w,x2))

                image[:, x1:x2] = self.foreground_intensity

    
    def overlay_landmarks(self, image, body_look_dir, dirs_towards_landmarks, landmark_distances, landmark_shape=['Point']):

        # blink state
        if self.landmark_blink_enable and self.landmark_blink_rate > 0:
            if time.time() - self.landmark_blink_time > 1 / (2*self.landmark_blink_rate):
                self.landmark_blink_state = not self.landmark_blink_state
                self.landmark_blink_time = time.time()
            show_landmarks = self.landmark_blink_state
        else:
            show_landmarks = True

        if not show_landmarks or len(dirs_towards_landmarks) == 0:
            return image

        if len(landmark_shape) == 0:
            rospy.logerr('critical error: landmark_shape is empty; killing program')
            assert(False)
        if len(landmark_shape) == 1:
            landmark_shape = landmark_shape * len(dirs_towards_landmarks)

        elif len(landmark_shape) != len(dirs_towards_landmarks):
            rospy.logerr('lenth of landmark shape input does not match length of dirs_towards_landmarks; defaulting to first landmark shape')
            landmark_shape = [landmark_shape[0]] * len(dirs_towards_landmarks)

        # compute pixel locations for landmarks within the FOV        
        display_locations = []
        display_distances = []
        half_horiz_fov = self.implant_horiz_fov / 2.0
        half_vert_fov = self.implant_vert_fov / 2.0        
        for i, landmark_direction in enumerate(dirs_towards_landmarks):
            
            # compute angular offset from center of FOV
            angle_horiz = utility.unit_vector_horiz_diff_deg(body_look_dir, landmark_direction)
            angle_vert = utility.unit_vector_vert_diff_deg(body_look_dir, landmark_direction)
            
            # skip landmarks that are not forward of camera
            if abs(angle_horiz) > 90.0:
                continue

            # convert angular offset to pixel offset from FOV origin
            # use a linear angular <-> pixel offset relationship across FOV
            #  Note: the conversion from angular offset to pixel offset is linear
            #        since we are doing this converion for a rectified pixel space
            #        (i.e., shifting by one pixel produces the same angular shift across
            #         the entire image, which requires rectification and would not hold
            #         for an unrectified pin-hole camera model)
            angle_norm_horiz = angle_horiz / half_horiz_fov
            angle_norm_vert = angle_vert / half_vert_fov
            landmark_pixel_x = round(self.implant.implant_w/2 + (self.implant.implant_w/2 * angle_norm_horiz))
            landmark_pixel_y = round(self.implant.implant_h/2 - (self.implant.implant_h/2 * angle_norm_vert))
            display_locations.append((landmark_pixel_y, landmark_pixel_x))
            display_distances.append(landmark_distances[i])
        
        # generate blank image with background intensity 
        #image = np.ones((self.implant.implant_h, self.implant.implant_w), dtype=np.uint8) * self.background_intensity

        # add landmarks to image
        if self.landmark_blink_state:

            for i, pixel_loc in enumerate(display_locations):

                # compute landmark size in units of implant pixels
                if self.landmark_scaling == 'Fixed':
                    landmark_size = self.landmark_size

                elif self.landmark_scaling == 'Dynamic':
                    # calculate projected landmark size based on distance
                    landmark_extent_theta = 2 * np.degrees(np.arctan(0.2195/(2*display_distances[i])))
                    landmark_size = (landmark_extent_theta / self.implant_horiz_fov) * self.implant.implant_w
                    landmark_size = max(1,landmark_size)    # don't allow zero size
                    
                if landmark_shape[i] == 'Point': 

                    # compute landmark extent
                    landmark_half_size = landmark_size / 2.0
                    x1 = math.ceil(pixel_loc[1] - landmark_half_size)
                    x2 = x1 + landmark_size
                    y1 = math.ceil(pixel_loc[0] - landmark_half_size)
                    y2 = y1 + landmark_size
                    
                    # python round is screwed up!! :(((((
                    # x2 = round(pixel_loc[1] + landmark_half_size)
                    # y2 = round(pixel_loc[0] + landmark_half_size)

                    # check if any part of landmark extent overlaps the FOV
                    if (x1 <= self.implant.implant_w-1 and x2 >= 0 and y1 <= self.implant.implant_h-1 and y2 >= 0):

                        # limit extent to portion within FOV
                        x1 = int(max(0,x1))
                        x2 = int(min(self.implant.implant_w,x2))
                        y1 = int(max(0,y1))
                        y2 = int(min(self.implant.implant_h,y2))

                        # draw landmark in FOV
                        image[y1:y2, x1:x2] = self.foreground_intensity

                elif landmark_shape[i] == 'Pillar':
                    
                    # compute landmark extent
                    landmark_half_size = landmark_size / 2.0
                    x1 = math.ceil(pixel_loc[1] - landmark_half_size)
                    x2 = x1 + landmark_size

                    # check if any part of landmark extent overlaps the FOV
                    if (x1 <= self.implant.implant_w-1 and x2 >= 0):

                        # limit extent to portion within FOV
                        x1 = int(max(0,x1))
                        x2 = int(min(self.implant.implant_w,x2))

                        # draw landmark in FOV
                        image[:, x1:x2] = self.foreground_intensity

                else:
                    rospy.logwarn("Unrecognized landmark type, landmarks cannot be visually processed")
        
        # # publish image
        # self.sendVisualFeedback(image, rospy.Time.now())


    def process_argus_filter(self, rgbImg):
        """
        Run the Argus image pipeline and publish the 10x6 stimulation image
        
        Params:
            rgbImg          full-res RGB image
        """
        # process the Argus vision pipeline
        stim_img = self.argus_pipeline.RunVisionPipeline(rgbImg)
        return stim_img

        # # publish image
        # self.sendVisualFeedback(stim_img, rospy.Time.now())


    def process_obstacle_filter(self, depthImg, semanticImg):
        """
        [DEPRECATED]
        Compute an obstacle image using image processing of the current sensor frame
        and publish the visual feedback image

        Params:
            depthImg        full-res raw depth image
            semanticImg     full-res image of semantic label values
        """

        # process obstacle filter
        use_connected_components = False
        depth_intensity_scaling = True
        img = self.visual_processing.find_obstacles(depthImg, semanticImg, self.max_depth, 
                    use_connected_components, depth_intensity_scaling)
        return img

        # # publish image
        # self.sendVisualFeedback(img, rospy.Time.now())


    def process_obstacle_filter2(self, msg: ObstacleData, depth_intensity_scaling=True):
        """
        Compute an obstacle image using obstacle data from mapping (rather than
        using image processing of the current sensor frame) and publish the
        visual feedback image
        """

        #rospy.logwarn(f"\nsignatureId: {msg.signatureId}")
        #print(f" cameraModel (fx,fy,cx,cy,width,height): {self.fx} {self.fy} {self.cx} {self.cy} {self.caminfo.width} {self.caminfo.height}")

        # transform from camera to base_link
        q = msg.T_cam_pts.orientation
        T = transformations.quaternion_matrix(np.array([q.x, q.y, q.z, q.w]))
        R_cam_base = T[0:3,0:3]
        p_cam_base = np.array([msg.T_cam_pts.position.x, msg.T_cam_pts.position.y, msg.T_cam_pts.position.z])
        #print(" T_cam_pts:")
        #print(np.column_stack((T[0:3,:], p_cam_base)))
            
        # parse data to extract 3D points
        #print(f" Base frame points:")
        dataImgs = []
        numTotalPoints = 0
        for data in msg.pointClouds:
            dataImg = self.cv_bridge.imgmsg_to_cv2(data, desired_encoding="passthrough")
            dataImgs.append(dataImg)
            if dataImg.shape[0] != 1:
                rospy.logerr("invalid obstacleData format")
            numTotalPoints += dataImg.shape[1]
        pts = np.empty([numTotalPoints, 3], dtype=np.float)
        pt_idx = 0
        for img_idx, dataImg in enumerate(dataImgs):
            # if pt_idx < 3:
            #     print(f" obstacleId: {msg.obstacleIds[img_idx]}")
            numPoints = dataImg.shape[1]
            for i in range(0,numPoints):
                pts[pt_idx,:] = dataImg[0,i,0:3]   # x,y,z (skip rgb)
                # if pt_idx < 3:
                #     print(f"  {pts[pt_idx,0]} {pts[pt_idx,1]} {pts[pt_idx,2]}")
                pt_idx += 1

        # transform points from base frame to camera frame
        camPts = np.matmul(pts, R_cam_base.T) + p_cam_base

        # project 3D points onto image frame
        uvdepth = utility.project_point_to_img(camPts, self.fx, self.fy, self.cx, self.cy)
        u = uvdepth[:,0].astype(int)
        v = uvdepth[:,1].astype(int)
        depth = uvdepth[:,2]

        # remove points outside the image border or beyond max depth
        skipIdx = np.where((u < 0) | (u > self.caminfo.width-1) | 
                            (v < 0) | (v > self.caminfo.height-1) | 
                            (depth > self.max_depth))
        u = np.delete(u, skipIdx)  # x-axis
        v = np.delete(v, skipIdx)  # y-axis
        depth = np.delete(depth, skipIdx)

        # generate visual feedback
        if depth_intensity_scaling:
            img = np.zeros((self.caminfo.height, self.caminfo.width), np.uint8)
            img[v,u] = ((self.max_depth - depth) / self.max_depth * 255).astype(int)
        else:
            # build image of obstacle points
            img = np.zeros((self.caminfo.height, self.caminfo.width), np.uint8)
            img[v,u] = 255   
        
        # crop to implant roi (FOV width/height mapped to visual feedback)
        img_roi = self.implant.crop_to_roi(img)

        # downsample to implant resolution
        img_out1 = self.visual_processing.downsample_image(img_roi, self.implant.implant_h, self.implant.implant_w, "max_value")

        # Canny edge detection
        edges = cv2.Canny(img_out1, 30, 200)
        
        # Finding Contours
        contours, hier = cv2.findContours(edges, cv2.RETR_TREE, cv2.CHAIN_APPROX_NONE)
        
        img_out2 = copy.deepcopy(img_out1)     
        cv2.drawContours(img_out2, contours, -1, (200,0,0), 1)
        
        # close holes caused by sparse obstacle data
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT,(3,3))
        img_out2 = cv2.morphologyEx(img_out2, cv2.MORPH_CLOSE, kernel, iterations = 1)
        
        # Idea of finding the centroid work most of the time, at some frames some contours are missing 
        # center point or a point at all
        #  Perhaps use all initial depth position and intensity as seeds ....

        # second pass to get centroids
        #  threshold the diff image so that we get the foreground
        #thresholded = cv2.threshold(img_out2, 25, 255, cv2.THRESH_BINARY)[1]
    
        #  contours on updated 
        #contours, hier = cv2.findContours(thresholded, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)

        # centers = []
        # for contour in contours:
        #     moments = cv2.moments(contour)
        #     area = moments['m00']
        #     mean_x = moments['m10'] / (area + 1e-5)
        #     mean_y = moments['m01'] / (area + 1e-5)
        #     centers.append(np.array([math.floor(mean_x), math.floor(mean_y)], dtype=np.uint8))
        
        # intesity scaling based correction
        #img_out3 = utility.regionGrowningCorrection(img_out2, centers, 1)
        
        # publish debug images
        img_debug = self.implant.draw_roi_on_image(img)
        # full-res, uncropped image of obstacle points
        self.publishDebugObstacleImg1(img_debug, msg.header.stamp)

        # for development
        # msgOut = self.cv_bridge.cv2_to_imgmsg(img_out2, encoding="passthrough")
        # msgOut.header.stamp = msg.header.stamp
        # self.pubDebugObstacleImgCorrection.publish(msgOut)

        return img_out2


    def process_depth_filter(self, depthImg):
        """
        Compute depth-encoded image and publish the 10x6 stimulation image

        Params:
            depthImg        full-res raw depth image
        """        

        # crop to implant ROI
        cropDepthImg = self.implant.crop_to_roi(depthImg)
        
        # remove values beyond max depth
        max_depth_value = self.max_depth * 1000
        cropDepthImg[(cropDepthImg > max_depth_value)] = 0

        # convert to grayscale
        if self.depth_filter_invert:
            # distant objects appear bright
            grayImg = ((cropDepthImg / max_depth_value) * 255).astype(np.uint8)
        else:
            # near objects appear bright
            zero_idx = np.where(cropDepthImg == 0)
            grayImg = 255 - ((cropDepthImg / max_depth_value) * 255).astype(np.uint8)
            grayImg[zero_idx] = 0   # restore zero values (since inversion sets these to max brightness)

        # downsample to implant resolution
        implantImg = cv2.resize(grayImg, (self.implant.implant_w, self.implant.implant_h))

        return implantImg

        # # publish image
        # self.sendVisualFeedback(implantImg, rospy.Time.now())


    def process_passthrough(self, rgbImg):

        # crop to implant ROI
        img = self.implant.crop_to_roi(rgbImg)

        # compute gray scale image
        grayImg = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)

        # downsample to implant resolution
        implantImg = cv2.resize(grayImg, (self.implant.implant_w, self.implant.implant_h))

        return implantImg

        # # publish image
        # self.sendVisualFeedback(implantImg, rospy.Time.now())        
