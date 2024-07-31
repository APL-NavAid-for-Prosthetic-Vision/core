#!/usr/bin/env python

# Python Imports
from cmath import pi
import numpy as np
import math
import time
from enum import Enum
import cv2
from threading import Lock

import copy

import rospy
from cv_bridge import CvBridge
from sensor_msgs.msg import Image
from geometry_msgs.msg import Quaternion
from rtabmap_ros.msg import ObstacleMapData
from tf import transformations
from image_geometry import PinholeCameraModel

from core.AppCfg import AppCfg
from core.StimROI import StimROI
from core import utility
from core.VisionProcessing import VisionProcessing
from core.VisionProcessing_Argus import VisionProcessing_Argus


class VisionMode(Enum):
    NONE = 1
    PASSTHROUGH = 2
    DEPTH = 3
    ARGUS = 4
    MAP_OBSTACLE = 5
    ONLY_OVERLAYS = 6


class VisionFeedback:
    """
    The class contains state information and processing routines used
    by CoreNode for vision feedback.
    """

    ft_to_meters = 0.3048

    def __init__(self, stimROI: StimROI):
        
        self.cv_bridge = CvBridge()
        self.stimROI = stimROI
        self.argus_pipeline = VisionProcessing_Argus(stimROI)
        self.vision_processing = VisionProcessing(stimROI)

        # ROS parameters
        app_cfg = AppCfg()

        self.caminfo = app_cfg.get_cam_cfg()
        self.fx = self.caminfo.K[0]
        self.fy = self.caminfo.K[4]
        self.cx = self.caminfo.K[2]
        self.cy = self.caminfo.K[5]
        self.cam_fov_w_rad = 2. * np.arctan2(self.caminfo.width, 2.*self.fx)
        self.cam_fov_h_rad = 2. * np.arctan2(self.caminfo.height, 2.*self.fy)
        self.cam_fov_w_deg = np.rad2deg(self.cam_fov_w_rad)
        self.cam_fov_h_deg = np.rad2deg(self.cam_fov_h_rad)
        cam_model = PinholeCameraModel()   
        cam_model.fromCameraInfo(self.caminfo)
        self.projMat = cam_model.projectionMatrix()



        ## ------_ HST Settings -------- ##
        
        # Obstacle Test
        #self.max_depth = 4.0    # meters, this is the maximum displayed depth
        #self.max_depth = 3.0    # meters, this is the maximum displayed depth
        
        # Nav Test
        self.max_depth = 5.0    # meters, this is the maximum displayed depth

        ## ------_ HST Settings -------- ##


        # settings
        # vision feedback parameters
        #
        #  Note: There is no update rate on vision feedback since this should
        #        be processed immediately to prevent adding vision latency on
        #        top of the Argus device's already limited vision update rate.
        #
        #        In order to simulate the limited vision update rate of the Argus
        #        when using the VR headset, a vision update rate may be added
        #        to the node running the VR headset if desired, which will not impact 
        #        the feedback rate when using the Argus device.
        #

        self.enable_vision_override = False
        self.enable_vision_override_lock = Lock()

        self.mode = VisionMode.DEPTH
        self.enable_feedback = True
        self.foreground_max_intensity = 225
        self.foreground_min_intensity = 30
        self.background_intensity = 0
        self.overlay_intensity = 255
        self.remove_ground_plane = True
        # depth settings
        self.min_depth = 1.0    # meters, this is the depth at which intensity scaling begins
                                #         (i.e., depths below this value are not actually clipped)
        #self.max_depth = 4.0    # meters, this is the maximum displayed depth
        self.invert_depth_intensity = False
        # landmarks
        self.show_landmark_mode = 'None' # one of: {'None', 'Selected', 'All'}
        self.show_occluded_landmarks = False
        self.limit_landmark_visibility_depth = False
        self.landmark_max_depth_ft = 30.0
        self.landmark_shape = 'Pillar' #one of: {'Pillar', 'Point'}
        self.landmark_size = 0.1
        self.landmark_scaling = 'Dynamic' #one of {'Fixed', 'Dynamic'}
        self.landmark_blink_enable = False
        self.landmark_blink_rate = 1.5
        self.landmark_shape_elevation_clipping = False
        # nav goals
        self.show_goal_mode = 'None' # one of: {'None', 'Waypoint', 'FinalGoal', 'Path'}
        self.show_occluded_goals = False
        self.limit_goal_visibility_depth = False
        self.goal_max_depth_ft = 30.0
        self.goal_shape = 'Pillar'   #one of: {'Pillar', 'Point'}
        self.goal_size = 0.1
        self.goal_scaling = 'Dynamic' #one of {'Fixed', 'Dynamic'}
        self.goal_blink_enable = True
        self.goal_blink_rate = 1.5
        self.goal_shape_elevation_clipping = True
        # visual cueing
        self.goal_cueing_outside_fov = False
        self.landmark_cueing_outside_fov = False
        self.visual_cueing_size = 2
        self.visual_cueing_blink_rate = 1.5
        self.goal_reached_cueing = False
        self.goal_reached_max_blinks = 2  # setting to blinks twice

        # state
        # landmarks
        self.landmark_blink_state = True
        self.landmark_blink_time = time.time()
        # nav goals
        self.goal_blink_state = True
        self.goal_blink_time = time.time()
        # visual cueing
        self.visual_cueing_goal_reached_blink_state = False
        self.visual_cueing_goal_reached_blink_time = time.time()
        self.goal_reached_blink_counts = 0
        self.visual_cueing_blink_state = True
        self.visual_cueing_blink_time = time.time()

        # debug
        self.pub_debug_count = 0

        # ROS Publishers
        self.pubVisionFeedback = rospy.Publisher("/feedback/vision", Image, queue_size=1)
        self.pub_vision_feedback_count = 0
        # parallel publisher for remote visualization
        # this is needed because remote monitor over wifi (TCP) impacts preformance of entire application
        #self.pubVisionFeedback_Vis = rospy.Publisher("/vis/feedback/vision", Image, queue_size=1)


    def setArgusFilterParameters(self, dog_WeightCenter, dog_WeightSurround, ce_ContrastGain, ce_InvariantPixelCountThreshold):
        self.argus_pipeline.weightCenter = dog_WeightCenter
        self.argus_pipeline.weightSurround = dog_WeightSurround
        self.argus_pipeline.contrastGain = ce_ContrastGain
        self.argus_pipeline.invariantPixelCountThreshold = ce_InvariantPixelCountThreshold
        

    def getArgusFilterParameters(self):
        return self.argus_pipeline.weightCenter, \
            self.argus_pipeline.weightSurround, \
            self.argus_pipeline.contrastGain, \
            self.argus_pipeline.invariantPixelCountThreshold


    def setEnableFeedback(self, state):
        self.enable_feedback = state
        if not self.enable_feedback:
            # send empty frame to clear vision feedback upon disable
            img = np.zeros([self.stimROI.stim_height, self.stimROI.stim_width], np.uint8)
            self.sendVisionFeedback(img, rospy.get_rostime())


    def setVisionOverrideEnable(self, state: bool):
        # need lock to prevent race condition with GUI process on vision feedback
        # while vision override is being set
        with self.enable_vision_override_lock:
            self.enable_vision_override = state
            return self.enable_vision_override


    def sendVisionFeedback(self, img, stamp=None):
        # need lock to prevent race condition with GUI process on vision feedback
        # while vision override is being set
        with self.enable_vision_override_lock:
            if self.enable_feedback and not self.enable_vision_override:
                self.publishVisionFeedback(img, stamp)


    def publishVisionFeedback(self, img, stamp=None):            
        """
        Publish image to vision feedback topic
        """
        self.pub_vision_feedback_count += 1
        msg = self.cv_bridge.cv2_to_imgmsg(img, encoding="passthrough")
        msg.header.seq = self.pub_vision_feedback_count
        if stamp:
            msg.header.stamp = stamp
        self.pubVisionFeedback.publish(msg)
        #self.pubVisionFeedback_Vis.publish(msg)


    # def publishDebugImg(self, img, publisher, stamp=None):
    #     """
    #     Publish debug image if any subscribers exist
    #     """
    #     if publisher.get_num_connections() > 0:
    #         self.pub_debug_count += 1
    #         msg = self.cv_bridge.cv2_to_imgmsg(img, encoding="passthrough")
    #         msg.header.seq = self.pub_debug_count
    #         if stamp:
    #             msg.header.stamp = stamp
    #         publisher.publish(msg)


    def process_passthrough(self, rgbImg):
        """
        Params:
            rgbImg      full resolution RGB image
        Return:
            grayImg     full resolution grayscale image
        """

        # compute gray scale image
        grayImg = cv2.cvtColor(rgbImg, cv2.COLOR_RGB2GRAY) 
        return grayImg

        # crop to implant ROI
        #img = self.stimROI.crop_to_roi(rgbImg)
        # compute gray scale image
        #grayImg = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY) 
        # downsample to implant resolution
        #stimImg = cv2.resize(grayImg, (self.stimROI.stim_width, self.stimROI.stim_height))
        #return stimImg


    def process_only_overlays(self, rgbImg):
        """
        Params:
            rgbImg      full resolution RGB image
        Return:
            grayImg     full resolution grayscale image
        """

        # create an empty image that is the same size as the input image
        blankImg = np.ones((rgbImg.shape[0], rgbImg.shape[1]), dtype=rgbImg.dtype) * self.background_intensity
        return blankImg


    def process_argus_filter(self, rgbImg):
        """
        Run the Argus image pipeline and return the 10x6 stimulation image

        Note: the 10x6 stimulation image rather than the full-res image is
              returned from this method because the Argus filter parameters
              are designed to operate on the specific resolution of the 10x6
              image stimulation image
        
        Params:
            rgbImg      full-res RGB image
        Return:
            stimImg     10x6 stimulation image
        """
        # process the Argus vision pipeline
        stimImg = self.argus_pipeline.RunVisionPipeline(rgbImg)
        return stimImg


    def process_depth_filter(self, depthImg, gnd_height, ceil_height, T_map2cam, debug_publisher=None):
        """
        Compute depth-based visual feedback

        Params:
            depthImg    full-res raw depth image
            gnd_height  ground reference height w.r.t to map
            T_map2cam   homogenuos form matrix (4x4 numpy array) with transfromation camera to map frame 
        Return:
            procImg     full-res processed image
        """        

        if debug_publisher is not None:
            img_offsets = (0,0)
        else:
            # limit processing to the visual ROI to save computation
            img_offsets = self.stimROI.get_rotated_square_crop_roi_bounds()[0:2]
        
        processImg = np.copy(depthImg)  # for some reason, depthImg is read-only here

        min_depth_thresh = self.min_depth * 1000
        max_depth_thresh = self.max_depth * 1000

        # remove values beyond max depth
        processImg[(processImg > max_depth_thresh)] = 0

        # remove ground pixels
        #timer = time.time()
        if self.remove_ground_plane and T_map2cam is not None:
            self.vision_processing.clear_depth_ground_ceiling_pixels(processImg, gnd_height, ceil_height, T_map2cam, img_offsets)
        #rospy.logwarn(f"Time for ground removal {time.time() - timer}")
        else:
            rospy.logwarn("VisionProcessing: T_map2cam not initialized, ground not removed from depth image")

        # if debug_publisher is None:
        #     # crop to ROI in advance to save computation
        #     processImg = self.stimROI.crop_to_roi(processImg, interp=cv2.INTER_NEAREST)

        # convert to grayscale for visualization
        if self.invert_depth_intensity:
            # distant objects are bright
            zero_idx = np.where(processImg == 0)
            sub_min_idx = np.where((processImg > 0) & (processImg < min_depth_thresh))
            grayImg = (((processImg - min_depth_thresh) / max_depth_thresh) * (self.foreground_max_intensity - self.foreground_min_intensity) + self.foreground_min_intensity).astype(np.uint8)
            grayImg[sub_min_idx] = self.foreground_min_intensity    # correct sub min depth threshold values
            grayImg[zero_idx] = self.background_intensity           # set zero values to background intensity
        else:
            # near objects are bright
            zero_idx = np.where(processImg == 0)
            sub_min_idx = np.where((processImg > 0) & (processImg < min_depth_thresh))
            grayImg = self.foreground_max_intensity - (((processImg - min_depth_thresh) / max_depth_thresh) * (self.foreground_max_intensity - self.foreground_min_intensity)).astype(np.uint8)
            grayImg[sub_min_idx] = self.foreground_max_intensity    # correct sub min depth threshold values
            grayImg[zero_idx] = self.background_intensity           # set zero values to background intensity (note intensity inversion has set these to max brightness)

        # # debug publishing
        # if debug_publisher is not None:
        #     # publish debug at full-res 
        #     debugImg = self.stimROI.draw_roi_on_image(grayImg)
        #     debugImg = np.stack((debugImg,)*3, axis=-1)  # convert to rgb
        #     self.publishDebugImg(debugImg, debug_publisher)
        #     # now crop to ROI
        #     grayImg = self.stimROI.crop_to_roi(grayImg, interp=cv2.INTER_NEAREST)

        # # downsample to implant resolution
        #stimImg = cv2.resize(grayImg, (self.stimROI.stim_width, self.stimROI.stim_height), cv2.INTER_NEAREST)
        #return stimImg

        return grayImg


    def process_map_obstacles_filter(self, msg: ObstacleMapData, depth_intensity_scaling=True, debug_publisher=None):
        """
        Compute an obstacle image using obstacle data from mapping (rather than
        using image processing of the current sensor frame) and publish the
        vision feedback image
        """

        #rospy.logwarn(f"\nsignatureId: {msg.signatureId}")
        #print(f" cameraModel (fx,fy,cx,cy,width,height): {self.fx} {self.fy} {self.cx} {self.cy} {self.caminfo.width} {self.caminfo.height}")

        # transform from camera to base_link
        q = msg.T_cam_pts.orientation
        R_cam_pts = transformations.quaternion_matrix(np.array([q.x, q.y, q.z, q.w]))[0:3,0:3]
        p_cam_pts = np.array([msg.T_cam_pts.position.x, msg.T_cam_pts.position.y, msg.T_cam_pts.position.z])
        #print(" T_cam_pts:")
        #print(np.column_stack((R_cam_pts, p_cam_pts)))
            
        # parse data to extract 3D points
        #print(f" pts frame points:")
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

        # transform points from pts frame to camera frame
        camPts = np.matmul(pts, R_cam_pts.T) + p_cam_pts

        # project 3D points onto image frame
        uvdepth = utility.project_points_to_img(camPts, self.fx, self.fy, self.cx, self.cy)
        u = uvdepth[:,0].astype(int)
        v = uvdepth[:,1].astype(int)
        depth = uvdepth[:,2]

        # remove points outside the image border or beyond max depth
        skipIdx = np.where((u < 0) | (u > self.caminfo.width-1) | 
                            (v < 0) | (v > self.caminfo.height-1) | 
                            (depth > self.max_depth) | (depth < 0))
        u = np.delete(u, skipIdx)  # x-axis
        v = np.delete(v, skipIdx)  # y-axis
        depth = np.delete(depth, skipIdx)

        # generate vision feedback
        if depth_intensity_scaling:
            img = np.zeros((self.caminfo.height, self.caminfo.width), np.uint8)
            img[v,u] = ((self.max_depth - depth) / self.max_depth * (self.foreground_max_intensity - self.foreground_min_intensity) + self.foreground_min_intensity).astype(int)
        else:
            # build image of obstacle points
            img = np.zeros((self.caminfo.height, self.caminfo.width), np.uint8)
            img[v,u] = self.foreground_max_intensity
        
        # crop to implant roi (FOV width/height mapped to visual feedback)
        img_roi = self.stimROI.crop_to_roi(img)

        # downsample to implant resolution
        img_out1 = self.vision_processing.downsample_image(img_roi, self.stimROI.stim_height, self.stimROI.stim_width, "max_value")

        # Up sampling sparse points
        # Canny edge detection
        edges = cv2.Canny(img_out1, 30, 200)
        
        # Finding Contours
        contours, hier = cv2.findContours(edges, cv2.RETR_TREE, cv2.CHAIN_APPROX_NONE)
        
        img_out2 = copy.deepcopy(img_out1)     
        cv2.drawContours(img_out2, contours, -1, (200,0,0), 1)
        
        # close holes caused by sparse obstacle data
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT,(3,3))
        img_out2 = cv2.morphologyEx(img_out2, cv2.MORPH_CLOSE, kernel, iterations = 1)

        # apply erosion 
        # it removes the extract boundary added from drawing the countours
        img_out2 = cv2.erode(img_out2, kernel, iterations = 1)
    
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
        
        # # debug publisher
        # if debug_publisher is not None:
        #     img_debug = self.stimROI.draw_roi_on_image(img)
        #     self.publishDebugImg(img_debug, debug_publisher)

        # for development
        # msgOut = self.cv_bridge.cv2_to_imgmsg(img_out2, encoding="passthrough")
        # msgOut.header.stamp = msg.header.stamp
        # self.pubDebugObstacleImgCorrection.publish(msgOut)

        return img_out2


    # def process_obstacle_filter(self, depthImg, semanticImg):
    #     """
    #     [DEPRECATED]
    #     Compute an obstacle image using image processing of the current sensor frame
    #     and publish the vision feedback image

    #     Params:
    #         depthImg        full-res raw depth image
    #         semanticImg     full-res image of semantic label values
    #     """

    #     # process obstacle filter
    #     use_connected_components = False
    #     depth_intensity_scaling = True
    #     img = self.vision_processing.find_obstacles(depthImg, semanticImg, self.max_depth, 
    #                 use_connected_components, depth_intensity_scaling)
    #     return img

    #     # # publish image
    #     # self.sendVisionFeedback(img, rospy.Time.now())


    def overlay_nav_goal(self, image, goal_map, T_cam2map, gnd_height, ceil_height):

        # blink state
        if self.goal_blink_enable and self.goal_blink_rate > 0:
            if time.time() - self.goal_blink_time > 1 / (2*self.goal_blink_rate):
                self.goal_blink_state = not self.goal_blink_state
                self.goal_blink_time = time.time()
            show_goal = self.goal_blink_state
        else:
            show_goal = True
        if not show_goal:
            return

        # depth limit
        max_depth = None
        if self.limit_goal_visibility_depth:
            max_depth = self.goal_max_depth_ft * self.ft_to_meters

        # overlay goal point
        self.overlay_feature(image, goal_map, T_cam2map, gnd_height, ceil_height, 
                    self.goal_shape, self.goal_scaling, self.goal_size, max_depth, self.goal_shape_elevation_clipping)


    def overlay_landmarks(self, image, landmarks, T_cam2map, gnd_height, ceil_height):

        if len(landmarks) == 0:
            return

        # blink state
        if self.landmark_blink_enable and self.landmark_blink_rate > 0:
            if time.time() - self.landmark_blink_time > 1 / (2*self.landmark_blink_rate):
                self.landmark_blink_state = not self.landmark_blink_state
                self.landmark_blink_time = time.time()
            show_landmarks = self.landmark_blink_state
        else:
            show_landmarks = True
        if not show_landmarks:
            return

        # depth limit
        max_depth = None
        if self.limit_landmark_visibility_depth:
            max_depth = self.landmark_max_depth_ft * self.ft_to_meters

        # overlay each landmark
        for landmark in landmarks:

            if landmark.landmarkSize == 0.:
                landmark_size = self.landmark_size  # use default size
            else:
                landmark_size = landmark.landmarkSize

            landmark_location = np.array([
                landmark.landmarkPose_WorldCoords.translation.x,
                landmark.landmarkPose_WorldCoords.translation.y,
                landmark.landmarkPose_WorldCoords.translation.z])

            self.overlay_feature(image, landmark_location, T_cam2map, gnd_height, ceil_height, 
                        self.landmark_shape, self.landmark_scaling, landmark_size, max_depth, self.landmark_shape_elevation_clipping)

    
    def overlay_feature(self, image, pt_map, T_cam2map, gnd_height, ceil_height, shape="Point", scaling="Fixed", size=1.0, max_depth=None, elevation_clipping=True):
        """
        Params:
            image       full-res image on which to add the point overlay (image is modified in-place)
            pt_map      3D position of feature in map coordinates
            T_cam2map   transformation from map to camera coordinates
            gnd_height  the z reference height of the ground in map coordinates (meters)
            ceil_height the z reference height of the celing in map coordinates (meters)
            shape       must be one of {'Point', 'Pillar'}
            scaling     must be one of {'Fixed', 'Dynamic'}
            size        the size of the feature overlay in units of stimulation pixel size
            limit_visibility_depth     if True then point will only be shown if it is within the 'max_depth' distance of the camera
        """
        #rospy.logwarn("overlay_feature()")

        # transform feature position to camera and image coordinates
        pt_cam = utility.applyXfm3D(T_cam2map, pt_map)
        pt_pix = self.vision_processing.project3dToPixel(pt_cam, self.projMat)

        # check that feature is forward of the camera
        if pt_cam[2] < 0:
            return

        # feature distance check
        pt_distance = np.linalg.norm(pt_cam)
        if max_depth and pt_distance > max_depth:
            return

        # feature size
        # (scaled to units of stimulation pixels)
        stim_pixel_extent_deg = self.stimROI.stim_fov_w_deg / self.stimROI.stim_width
        cam_pixel_extent_deg = self.cam_fov_w_deg / self.caminfo.width
        stim_pixel_scale_factor = stim_pixel_extent_deg / cam_pixel_extent_deg
        if scaling == 'Fixed':
            # set the projected feature size as a fixed size in units of stimulation pixels
            # here we treat "size" as the number of stimulation pixels
            feature_width_pix = size * stim_pixel_scale_factor
            
        elif scaling == 'Dynamic':
            # calculate projected feature size based on the physical size
            # of the feature and distance to feature
            # here treat "size" as the physical width of the feature in meters
            feature_width_deg = 2 * np.degrees(np.arctan(size/(2*pt_distance)))
            feature_width_pix = (feature_width_deg / self.cam_fov_w_deg) * self.caminfo.width
        else:
            rospy.logerr("Unrecognized scaling type, point cannot be overlayed")
            return
        # don't let feature width be less than the size of one stimulation pixel
        #
        #   NOTE: the feature width here is defined in terms of camera pixels
        #         => the minimum pixel width is defined by the scale factor
        #         to convert camera pixels to stimulaiton pixels
        #
        feature_width_pix = max(stim_pixel_scale_factor, feature_width_pix)

        # feature shape
        if shape == 'Point': 

            # compute goal bounds
            half_width = feature_width_pix / 2.0
            x1 = math.ceil(pt_pix[0] - half_width)
            x2 = x1 + feature_width_pix
            y1 = math.ceil(pt_pix[1] - half_width)
            y2 = y1 + feature_width_pix
        
            # check if any part of goal overlaps the image
            if (x1 <= self.caminfo.width-1 and x2 >= 0 and y1 <= self.caminfo.height-1 and y2 >= 0):
                # find portion of goal bounds within the image
                x1 = int(max(0,x1))
                x2 = int(min(self.caminfo.width-1,x2))
                y1 = int(max(0,y1))
                y2 = int(min(self.caminfo.height-1,y2))

                #rospy.logwarn(f"restricted point bounds {x1} {x2} {y1} {y2}")
                # draw goal
                image[y1:y2+1, x1:x2+1] = self.overlay_intensity

        elif shape == 'Pillar':

            # compute the bottom and top pixels for the vertical pillar center line
            # centered on the goal location and extendeing from ground to ceiling
            #
            #  NOTE: this routine assumes that the roll axis of the camera is level with the horizon
            #
            bottom_pix, top_pix = self.vision_processing.compute_vertical_pillar_pixels(
                    pt_map, T_cam2map, gnd_height, ceil_height, None, elevation_clipping)
                    
            if bottom_pix is not None and top_pix is not None:
                # compute the pillar bounds
                #
                #  NOTE: the top of the pillar has the smallest y-value because the y-axis
                #        is inverted in the image
                #
                half_width = feature_width_pix / 2.0
                x1 = math.ceil(bottom_pix[0] - half_width)
                x2 = x1 + feature_width_pix
                y1 = math.ceil(top_pix[1])      
                y2 = math.ceil(bottom_pix[1])

                # with np.printoptions(precision=1, suppress=True):
                #     rospy.logwarn(f"cam {pt_cam}   bottom {bottom_pix}  top {top_pix}   bounds {int(x1)} {int(x2)} {int(y1)} {int(y2)}")
                #     #rospy.logwarn(f"map {pt_map}   cam {pt_cam}   dist {pt_distance:.1f}   bounds {int(x1)} {int(x2)} {int(y1)} {int(y2)}")

                # check if any part of the pillar overlaps the image
                if (x1 <= self.caminfo.width-1 and x2 >= 0 and y1 <= self.caminfo.height-1 and y2 >= 0):
                    # find portion of pillar bounds within the image
                    x1 = int(max(0,x1))
                    x2 = int(min(self.caminfo.width-1,x2))
                    y1 = int(max(0,y1))
                    y2 = int(min(self.caminfo.height-1,y2))
                    # draw pillar
                    image[y1:y2+1, x1:x2+1] = self.overlay_intensity

        else:
            rospy.logerr("Unrecognized feature shape, feature cannot be overlayed")
            return


    def cue_point_outside_roi_fov(self, roiImage, body_look_dir, dir_towards_pt):
        """
        Check if point is outside FOV and if so then display a blinking cue on the 
        ROI image border to indicate the direction towards the point

        NOTE: this routine only works correctly for a non-rotated ROI since it only
            blinks the left or right border of the ROI grid

        Params
            roiImg          the cropped and down-sampled stimulation image 
            body_look_dir   the look direction of the body frame in map coordinates (deg)
            dir_towards_pt  the offset vector from the body origin to the point in map coordinates (deg)
        """

        #rospy.logerr("cue_point_outside_roi_fov")

        # blink state
        if (time.time() - self.visual_cueing_blink_time) > (1 / (2.*self.visual_cueing_blink_rate)):
            self.visual_cueing_blink_state = not self.visual_cueing_blink_state
            self.visual_cueing_blink_time = time.time()
        if not self.visual_cueing_blink_state:
            return        

        # compute pixel location of goal within the FOV
        half_horiz_fov = self.stimROI.stim_fov_w_deg / 2.0
        #half_vert_fov = self.stimROI.stim_fov_h_deg / 2.0
        
        # compute angular offset of goal from center of FOV
        angle_horiz = utility.unit_vector_horiz_diff_deg(body_look_dir, dir_towards_pt)
        #angle_vert = utility.unit_vector_vert_diff_deg(body_look_dir, dir_towards_pt)

        if angle_horiz < -half_horiz_fov:
            # cue left
            roiImage[:, 0:self.visual_cueing_size] = 255

        elif angle_horiz > half_horiz_fov:
            # cue right
            roiImage[:, -self.visual_cueing_size:] = 255

    
    def overlay_goal_reached_cue_roi(self, roiImg) -> bool:
        """
        This methods overlays a visual cue that the goal has been reached

        Returns:
        visual_cue_completed : a bool with the state of completion of the cue, it might take couple iteration for completion
        """

        # blink state
        if (time.time() - self.visual_cueing_goal_reached_blink_time) > (1 / self.visual_cueing_blink_rate):
            self.visual_cueing_goal_reached_blink_state = not self.visual_cueing_goal_reached_blink_state
            self.visual_cueing_goal_reached_blink_time = time.time()
            if self.visual_cueing_goal_reached_blink_state:
                self.goal_reached_blink_counts += 1
        if not self.visual_cueing_goal_reached_blink_state:
            # update state of completion for cue
            if self.goal_reached_blink_counts >= self.goal_reached_max_blinks:
                self.goal_reached_blink_counts = 0
                return True
            else:
                return False

        # gray scale 
        roiImg[:,:] = 255

        #rospy.logwarn(f" overlay_goal_reached_cue_roi: goal_reached_blink_counts={self.goal_reached_blink_counts}")

        # update state of completion for cue
        if self.goal_reached_blink_counts > self.goal_reached_max_blinks:
            self.goal_reached_blink_counts = 0
            return True
        else:
            return False
    

    
    ###-----------------###
    ### DEPRECATED Code ###
    ###-----------------###

    def overlay_nav_goal_on_roi(self, roiImg, body_look_dir, dir_towards_goal, pt_distance, path):
        """
        This method overlays the nav goal point on the precropped and downsampled ROI image

        NOTE: this method does not support a rotated ROI region and can only
              draw a pillar of unlimited vertical extent; for rotated ROI
              support, use the overlay_landmarks() method instead

        DEPRECATED: this method has not been maintained with the latest code changes
        """

        rospy.logwarn("overlay_nav_goal_on_roi() is deprecated method")
        #rospy.logerr("overlay_nav_goal_on_roi()")

        # compute pixel location of goal within the FOV
        half_horiz_fov = self.stimROI.stim_fov_w_deg / 2.0
        half_vert_fov = self.stimROI.stim_fov_h_deg / 2.0
        # compute angular offset of goal from center of FOV
        angle_horiz = utility.unit_vector_horiz_diff_deg(body_look_dir, dir_towards_goal)
        angle_vert = utility.unit_vector_vert_diff_deg(body_look_dir, dir_towards_goal)
        
        # convert angular offset to pixel offset from FOV origin
        # use a linear angular <-> pixel offset relationship across FOV
        #  Note: the conversion from angular offset to pixel offset is linear
        #        since we are doing this converion for a rectified pixel space
        #        (i.e., shifting by one pixel produces the same angular shift across
        #         the entire image, which requires rectification and would not hold
        #         for an unrectified pin-hole camera model)
        angle_norm_horiz = angle_horiz / half_horiz_fov
        angle_norm_vert = angle_vert / half_vert_fov
        goal_pixel_x = round(self.stimROI.stim_width/2 + (self.stimROI.stim_width/2 * angle_norm_horiz))
        goal_pixel_y = round(self.stimROI.stim_height/2 - (self.stimROI.stim_height/2 * angle_norm_vert))

        # skip visualization if goal is outside the camera's view
        if goal_pixel_x >= self.stimROI.stim_width or goal_pixel_x < 0:
            rospy.logerr(f"outside fov goal_pixel_x = {goal_pixel_x} goal_pixel_y = {goal_pixel_y}")
            return
            
        # blink state
        if self.goal_blink_enable and self.goal_blink_rate > 0:
            if time.time() - self.goal_blink_time > 1 / (2*self.goal_blink_rate):
                self.goal_blink_state = not self.goal_blink_state
                self.goal_blink_time = time.time()
            show_goal = self.goal_blink_state
        else:
            show_goal = True
        if not show_goal:
            return
        
        # goal size (units: implant pixels)
        if self.goal_scaling == 'Fixed':
            goal_size = self.goal_size
        elif self.goal_scaling == 'Dynamic':
            # calculate projected goal size based on distance to goal
            goal_extent_theta = 2 * np.degrees(np.arctan(0.2195/(2*goal_distance)))
            goal_size = (goal_extent_theta / self.stimROI.stim_fov_w_deg) * self.stimROI.stim_width
        goal_size = max(1,goal_size)    # don't allow zero size
        
        # goal shape
        if self.goal_shape == 'Point': 
            
            # compute goal extent
            goal_half_size = goal_size / 2.0
            x1 = math.ceil(goal_pixel_x - goal_half_size)
            x2 = x1 + goal_size
            y1 = math.ceil(goal_pixel_y - goal_half_size)
            y2 = y1 + goal_size
        
            # check if any part of goal extent overlaps the FOV
            if (x1 <= self.stimROI.stim_width-1 and x2 >= 0 and y1 <= self.stimROI.stim_height-1 and y2 >= 0):
                # limit extent to portion within FOV
                x1 = int(max(0,x1))
                x2 = int(min(self.stimROI.stim_width,x2))
                y1 = int(max(0,y1))
                y2 = int(min(self.stimROI.stim_height,y2))

            # draw goal in FOV
            roiImg[y1:y2, x1:x2] = self.overlay_intensity

        elif self.goal_shape == 'Pillar':

            # compute goal extent
            goal_half_size = goal_size / 2.0
            x1 = math.ceil(goal_pixel_x - goal_half_size)
            x2 = x1 + goal_size

            # check if any part of goal extent overlaps the FOV
            if (x1 <= self.stimROI.stim_width-1 and x2 >= 0):
                # limit extent to portion within FOV
                x1 = int(max(0,x1))
                x2 = int(min(self.stimROI.stim_width,x2))

            # draw goal in FOV
            roiImg[:, x1:x2] = self.overlay_intensity

        else:
            rospy.logwarn("Unrecognized goal type, goal cannot be drawn")


    def overlay_landmarks_on_roi(self, roiImg, body_look_dir, dirs_towards_landmarks, landmark_distances):
        """
        This method overlays the landmark points on the precropped and downsampled ROI image

        NOTE: this method does not support a rotated ROI region and can only
              draw a pillar of unlimited vertical extent; for rotated ROI
              support, use the overlay_landmarks() method instead

        DEPRECATED: this method has not been maintained with the latest code changes
        """

        rospy.logwarn("overlay_landmarks_on_roi() is deprecated method")

        # blink state
        if self.landmark_blink_enable and self.landmark_blink_rate > 0:
            if time.time() - self.landmark_blink_time > 1 / (2*self.landmark_blink_rate):
                self.landmark_blink_state = not self.landmark_blink_state
                self.landmark_blink_time = time.time()
            show_landmarks = self.landmark_blink_state
        else:
            show_landmarks = True

        if not show_landmarks or len(dirs_towards_landmarks) == 0:
            return

        # compute pixel locations for landmarks within the FOV        
        display_locations = []
        display_distances = []
        half_horiz_fov = self.stimROI.stim_fov_w_deg / 2.0
        half_vert_fov = self.stimROI.stim_fov_h_deg / 2.0        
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
            landmark_pixel_x = round(self.stimROI.stim_width/2 + (self.stimROI.stim_width/2 * angle_norm_horiz))
            landmark_pixel_y = round(self.stimROI.stim_height/2 - (self.stimROI.stim_height/2 * angle_norm_vert))
            display_locations.append((landmark_pixel_y, landmark_pixel_x))
            display_distances.append(landmark_distances[i])

        # add landmarks to image
        if self.landmark_blink_state:

            for i, pixel_loc in enumerate(display_locations):

                # compute landmark size in units of implant pixels
                if self.landmark_scaling == 'Fixed':
                    landmark_size = self.landmark_size

                elif self.landmark_scaling == 'Dynamic':
                    # calculate projected landmark size based on distance
                    landmark_extent_theta = 2 * np.degrees(np.arctan(0.2195/(2*display_distances[i])))
                    landmark_size = (landmark_extent_theta / self.stimROI.stim_fov_w_deg) * self.stimROI.stim_width
                    landmark_size = max(1,landmark_size)    # don't allow zero size

                else:
                    rospy.logerr('Invalid landmark_scaling option')


                if self.landmark_shape == 'Point': 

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
                    if (x1 <= self.stimROI.stim_width-1 and x2 >= 0 and y1 <= self.stimROI.stim_height-1 and y2 >= 0):

                        # limit extent to portion within FOV
                        x1 = int(max(0,x1))
                        x2 = int(min(self.stimROI.stim_width,x2))
                        y1 = int(max(0,y1))
                        y2 = int(min(self.stimROI.stim_height,y2))

                        # draw landmark in FOV
                        roiImg[y1:y2, x1:x2] = self.overlay_intensity

                elif self.landmark_shape == 'Pillar':
                    
                    # compute landmark extent
                    landmark_half_size = landmark_size / 2.0
                    x1 = math.ceil(pixel_loc[1] - landmark_half_size)
                    x2 = x1 + landmark_size

                    # check if any part of landmark extent overlaps the FOV
                    if (x1 <= self.stimROI.stim_width-1 and x2 >= 0):

                        # limit extent to portion within FOV
                        x1 = int(max(0,x1))
                        x2 = int(min(self.stimROI.stim_width,x2))

                        # draw landmark in FOV
                        roiImg[:, x1:x2] = self.overlay_intensity

                else:
                    rospy.logwarn("Unrecognized landmark type, landmarks cannot be visually processed")
        
