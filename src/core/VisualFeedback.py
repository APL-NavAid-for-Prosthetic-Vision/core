#!/usr/bin/env python

# Python Imports
import numpy as np
import math
import time
from enum import Enum
import cv2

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


class VisualMode(Enum):
    TARGET_LANDMARK = 1
    ARGUS_FILTER = 2
    OBSTACLE_FILTER = 3
    DEPTH_FILTER = 4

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
        app_cfg = AppCfg()

        userinfo = app_cfg.get_userinfo()
        self.horiz_fov = userinfo['implant']["fov_w"]
        self.vert_fov = userinfo['implant']["fov_h"]

        self.caminfo = app_cfg.get_caminfo()
        self.fx = self.caminfo.K[0]
        self.fy = self.caminfo.K[4]
        self.cx = self.caminfo.K[2]
        self.cy = self.caminfo.K[5]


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
        self.mode = VisualMode.OBSTACLE_FILTER
        self.enable_feedback = True
        self.override_feedback = False
        self.blink_enabled = False

        self.feedback_update_rate = 12
        self.foreground_intensity = 255
        self.background_intensity = 13
        self.landmark_size = 1
        self.blink_rate = 0.0
        self.max_depth = 5.0    # meters
        self.depth_filter_invert = False
        
        # state parameters
        self.blink_state = True
        self.blink_time = time.time()
        self.pub_visual_feedback_count = 0
        
        # ROS Publishers
        self.pubVisualFeedback = rospy.Publisher("/feedback/visual", Image, queue_size=1)


    def pubVisualFeedback(self, img, stamp):
        """
        Publish the provided image to visual feedback topic
        """
        self.pub_visual_feedback_count += 1
        msg = self.cv_bridge.cv2_to_imgmsg(img, encoding="passthrough")
        msg.header.seq = self.pub_visual_feedback_count
        msg.header.stamp = stamp
        self.pubVisualFeedback.publish(msg)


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

            angle_horiz = utility.unit_vector_horiz_diff_deg(body_look_dir, landmark_direction)
            angle_vert = utility.unit_vector_vert_diff_deg(body_look_dir, landmark_direction)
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
        self.pubVisualFeedback(image)

    
    def process_argus_filter(self, rgbImg):
        """
        Run the Argus image pipeline and publish the 10x6 stimulation image
        
        Params:
            rgbImg          full-res RGB image
        """
        rospy.logwarn("process_argus_filter")

        # process the Argus vision pipeline
        stim_img = self.argus_pipeline.RunVisionPipeline(rgbImg)

        # publish image
        image_msg = self.cv_bridge.cv2_to_imgmsg(stim_img, encoding="passthrough")
        self.pubVisualFeedback.publish(image_msg)


    def process_obstacle_filter(self, depthImg, semanticImg):
        """
        Find obstacles in view and publish the 10x6 stimulation image

        Params:
            depthImg        full-res raw depth image
            semanticImg     full-res image of semantic label values
        """
        rospy.logwarn("process_obstacle_filter")

        # process obstacle filter
        use_connected_components = False
        depth_intensity_scaling = True
        img = self.visual_pipeline.find_obstacles(depthImg, semanticImg, self.max_depth, 
            use_connected_components, depth_intensity_scaling)

        # publish image
        image_msg = self.cv_bridge.cv2_to_imgmsg(img, encoding="passthrough")
        self.pubVisualFeedback.publish(image_msg)


    def process_obstacle_filter2(self, msg: ObstacleData):

        signatureId = msg.signatureId
        obstacleIds = msg.obstacleIds
        dataArray = msg.pointClouds

        rospy.logwarn(f"\nsignatureId: {signatureId}")

        print(f" cameraModel (fx,fy,cx,cy,width,height): {self.fx} {self.fy} {self.cx} {self.cy} {self.caminfo.width} {self.caminfo.height}")

        q = msg.T_cam_pts.orientation
        T = transformations.quaternion_matrix(np.array([q.x, q.y, q.z, q.w]))
        R_cam_base = T[0:3,0:3]
        p_cam_base = np.array([msg.T_cam_pts.position.x, msg.T_cam_pts.position.y, msg.T_cam_pts.position.z])
        print(" T_cam_pts:")
        print(np.column_stack((T[0:3,:], p_cam_base)))
            
        # parse data to extract 3D points
        print(f" Base frame points:")
        dataImgs = []
        numTotalPoints = 0
        for data in dataArray:
            dataImg = self.cv_bridge.imgmsg_to_cv2(data, desired_encoding="passthrough")
            dataImgs.append(dataImg)
            if dataImg.shape[0] != 1:
                print("invalid obstacleData format")
            numTotalPoints += dataImg.shape[1]
        pts = np.empty([numTotalPoints, 3], dtype=np.float)
        pt_idx = 0
        for img_idx, dataImg in enumerate(dataImgs):
            if pt_idx < 3:
                print(f" obstacleId: {obstacleIds[img_idx]}")
            numPoints = dataImg.shape[1]
            for i in range(0,numPoints):
                pts[pt_idx,:] = dataImg[0,i,0:3]   # x,y,z (skip rgb)
                if pt_idx < 3:
                    print(f"  {pts[pt_idx,0]} {pts[pt_idx,1]} {pts[pt_idx,2]}")
                pt_idx += 1
            
		# # Debug
		# rospy.logwarn(" (signatureId: %d):", signatureId);
		# int ptsCount = 0;
		# for (auto const& element : classIdCellsMap) {
		# 	unsigned int classId = element.first;
		# 	cv::Mat mat = element.second;
		# 	if (mat.rows != 1) {
		# 		UERROR("classIdCellsMap matrix does not have 1 row");
		# 	}
		# 	printf("classIdCellsMap[%u]\n", classId);
		# 	for (int i=0; i<mat.cols; ++i) {
		# 		const float * pixPtr = mat.ptr<float>(0, i);
		# 		printf(" %f %f %f\n", pixPtr[0], pixPtr[1], pixPtr[2]);
		# 		++ptsCount;
		# 		if (ptsCount >= 5) break;
		# 	}
		# 	if (ptsCount >= 5) break;
		# }

        # transform points from base frame to camera frame
        camPts = np.matmul(pts, R_cam_base.T) + p_cam_base

        print(" Camera frame points")
        for i in range(0,min(3,pts.shape[0])):
            print(f"  {camPts[i,0]} {camPts[i,1]} {camPts[i,2]}")

        # project 3D points onto image frame
        uvdepth = utility.project_point_to_img(camPts, self.fx, self.fy, self.cx, self.cy)

        print(" Depth image points")
        for i in range(0,min(3,uvdepth.shape[0])):
            print(f"  {uvdepth[i,0]} {uvdepth[i,1]} {uvdepth[i,2]}")

        u = np.clip(uvdepth[:,0], 0, self.caminfo.width-1).astype(int)
        v = np.clip(uvdepth[:,1], 0, self.caminfo.height-1).astype(int)
        #skipIdx = np.where((uvdepth[:,0] < 0) | (uvdepth[:,0] > self.caminfo.width-1) | 
        #         (uvdepth[:,1] < 0) | (uvdepth[:,1] > self.caminfo.height-1))

        # build image of obstacle points
        img = np.zeros((self.caminfo.height, self.caminfo.width), np.uint8)
        img[v,u] = 255
        # crop to implant roi
        img = self.implant.crop_to_roi(img)
        # downsample to implant resolution
        img = self.implant.downsample_to_implant_resolution(img)

        # publish image
        image_msg = self.cv_bridge.cv2_to_imgmsg(img, encoding="passthrough")
        self.pubVisualFeedback.publish(image_msg)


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

        # publish image
        image_msg = self.cv_bridge.cv2_to_imgmsg(implantImg, encoding="passthrough")
        self.pubVisualFeedback.publish(image_msg)


    def process_passthrough(self, rgbImg):

        # crop to implant ROI
        img = self.implant.crop_to_roi(rgbImg)

        # compute gray scale image
        grayImg = cv2.cvtColor(rgbImg, cv2.COLOR_RGB2GRAY)

