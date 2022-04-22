#!/usr/bin/env python

# Python Imports
from lib2to3.pgen2.driver import Driver
import os
import sys
import numpy as np
import math
from genpy import Time
from threading import Lock
from collections import deque

from core.utility import *

import time

# ROS Imports
import rospy
import tf
import tf_conversions
from tf.transformations import quaternion_matrix

from rospy.core import rospyinfo
from std_msgs.msg import UInt8
from std_msgs.msg import Bool
from rtabmap_ros.srv import *
from rtabmap_ros.msg import Landmark
from geometry_msgs.msg import PoseWithCovarianceStamped
from geometry_msgs.msg import Transform
from sensor_msgs.msg import Image
from nav_msgs.msg import Path as NavPath
from nav_msgs.msg import Odometry
from cv_bridge import CvBridge

from core.utility import *

#Custom Imports
from core.srv import *
from core.msg import *
from core.get_cfg import *
from core.Implant import Implant
from core.landmarks.argus_landmark import ArgusLandmark
# from core.landmarks.haptic_landmark import HapticLandmark
from core.landmarks.audio_landmark import AudioLandmark

class LandmarkDriver:
    def __init__(self):
        
        rospy.init_node('landmark_node', anonymous=False)
        self.cv_bridge = CvBridge()
        self.listener = tf.TransformListener()
        
        user_cfg = get_user_cfg()
        caminfo = get_caminfo()
        self.implant = Implant(user_cfg, caminfo) 

        # dynamically updating settings
        self.override_feedback = False
        self.haptics_enabled = True
        self.argus_enabled = True
        self.audio_enabled = True
        self.haptics_update_rate = 3
        self.argus_horiz_fov = 20
        self.argus_vert_fov = 12
        self.visual_intensity = 255
        self.visual_background = 13
        self.visual_size = "1x1"
        self.visual_blink_rate = 0
        self.landmark_dist_thresh = 1.0
        self.speech_period = 1.0

        # dynamically updating experiment parameters
        self.landmark_visibility = 'all'
        self.haptic_path = False
        self.haptics_invert_y = False

        # self.argus = ArgusLandmark(self.implant, horizontal_fov=self.argus_horiz_fov, 
        #                             vertical_fov=self.argus_vert_fov, background_scaler=self.visual_background,
        #                             visual_intensity=self.visual_intensity, visual_size='1x1', blink_rate=self.visual_blink_rate)
        # self.haptics = HapticLandmark(update_frequency=self.haptics_update_rate)
        #self.audio = AudioLandmark()

        self.landmark_update_rate = 0.8
        self.landmark_update_time = time.time()
        self.landmarks = []
        self.haptics_landmarks = []
        self.landmark_locations = []    # list of landmark locations in map coordinates
        self.haptics_landmark_locations = []
        self.odom_update_rate = 20
        self.mapping_updated = False
        self.mapping_msg = None
        self.mapping_time = 0
        self.last_feedback_update_time = 0    # time of last user feedback update from odometry
        self.last_odom_mapping_time = 0   # time of the odometry message matched to mapping message
        
        # matrices for tracking map pose
        self.T_map2body = None            # current map pose estimate (including updates from odometry)
        self.T_map2body_mapping = None    # map pose from last mapping update
        self.T_map2body_mapping_for_odom = None  # local copy for odometry callback so we don't need to lock as frequently
        self.T_body2odom_mapping = None   # odometry pose from last mapping update

        self.mapping_lock = Lock()
        self.odom_queue = deque(maxlen=1000)

        rospy.logwarn("REACHED SERVICE")
        # ROS subscribers
        rospy.Subscriber("/rtabmap/localization_pose", PoseWithCovarianceStamped, self.mapping_callback, queue_size=1, buff_size=65536)
        rospy.Subscriber("/t265/odom/sample", Odometry, self.odom_callback, queue_size=1000, buff_size=500*1000*2)
        
        rospy.Subscriber("/republish/0_rrt_pre_smooth", NavPath, self.path_callback)
        
        # ROS publishers
        self.visual_publisher = rospy.Publisher("/user_feedback_node/visual", Image)
        self.driver_data_publisher = rospy.Publisher("/landmark_node/driver_data", DriverData)
        self.argus_data_publisher = rospy.Publisher("/landmark_node/argus_driver_data", ArgusDriverData)
        self.haptic_data_publisher = rospy.Publisher("/landmark_node/haptic_driver_data", HapticDriverData)
        # Settings publishers
        self.visual_settings_publisher = rospy.Publisher("/landmark_node/argus_settings", ArgusSettings)
        self.haptic_settings_publisher = rospy.Publisher("/landmark_node/haptic_settings", HapticSettings)
        self.audio_settings_publisher = rospy.Publisher("/landmark_node/audio_settings", AudioSettings)

        self.update_settings()

        # RoS services
        self.update_settings_service = rospy.Service('/core/update_settings', UpdateSettings, self.handle_update_settings_request)

        
        rospy.spin()


    def update_landmarks(self):
        try:
            if self.landmark_visibility == 'all':
                query_service = rospy.ServiceProxy('/rtabmap/landmarks_available', LandmarksQuery)
                resp1 = query_service(LandmarksQueryRequest(False, 20.0))           
            elif self.landmark_visibility == 'selected':
                query_service = rospy.ServiceProxy('/rtabmap/selected_landmarks', SelectedLandmarks)
                resp1 = query_service(SelectedLandmarksRequest(True))
            else:
                resp1 = SelectedLandmarksResponse()
                resp1.landmarks = []
                
            
            haptic_query_service = rospy.ServiceProxy('/rtabmap/selected_landmarks', SelectedLandmarks)
            haptics_resp = haptic_query_service(SelectedLandmarksRequest(True))

            
            
        except rospy.ServiceException as e:
            print("Service call failed: %s"%e)
            return


        self.landmarks = resp1.landmarks
        self.haptics_landmarks = haptics_resp.landmarks
        self.update_landmark_locations()
        #print(landmark_locations)  
        return


    def update_landmark_locations(self):
        
        self.landmark_locations = []
        for landmark in self.landmarks:
            R_map2landmark_quat = [
                landmark.landmarkPose_WorldCoords.rotation.x,
                landmark.landmarkPose_WorldCoords.rotation.y,
                landmark.landmarkPose_WorldCoords.rotation.z,
                landmark.landmarkPose_WorldCoords.rotation.w
            ]
            R_map2landmark = tf.transformations.quaternion_matrix(R_map2landmark_quat)
            R_map2landmark = R_map2landmark[:3,:3]
            t_map2landmark = [
                landmark.landmarkPose_WorldCoords.translation.x,
                landmark.landmarkPose_WorldCoords.translation.y,
                landmark.landmarkPose_WorldCoords.translation.z
            ]
            T_map2landmark = BuildXfm3D(R_map2landmark[:3,:3], t_map2landmark)
            landmark_location_map = T_map2landmark[:3,3]

            self.landmark_locations.append(landmark_location_map)

        self.haptics_landmark_locations = []
        for landmark in self.haptics_landmarks:
            R_map2landmark_quat = [
                landmark.landmarkPose_WorldCoords.rotation.x,
                landmark.landmarkPose_WorldCoords.rotation.y,
                landmark.landmarkPose_WorldCoords.rotation.z,
                landmark.landmarkPose_WorldCoords.rotation.w
            ]
            R_map2landmark = tf.transformations.quaternion_matrix(R_map2landmark_quat)
            R_map2landmark = R_map2landmark[:3,:3]
            t_map2landmark = [
                landmark.landmarkPose_WorldCoords.translation.x,
                landmark.landmarkPose_WorldCoords.translation.y,
                landmark.landmarkPose_WorldCoords.translation.z
            ]
            T_map2landmark = BuildXfm3D(R_map2landmark[:3,:3], t_map2landmark)
            landmark_location_map = T_map2landmark[:3,3]

            self.haptics_landmark_locations.append(landmark_location_map)


    def get_body_location(self, Tnew2body):
        """
        Get body position and look direction in new coordinate frame
        where look direction is along the x-axis in the body frame
        """

        # extract translation
        body_pos = Tnew2body[:3,3]
        body_look_dir = Tnew2body[:3,:3].dot(np.array((1,0,0)))

        return body_pos, body_look_dir


    def path_callback(self, msg):
        
        #if path setting is off:
        if not self.haptic_path:
            return

        # Get TF tranform from world to cameras
        try:
            (trans,rot) = self.listener.lookupTransform('/device_base/base_link', '/world', rospy.Time(0))
        except (tf.LookupException, tf.ConnectivityException, tf.ExtrapolationException):
            return
        F = quaternion_matrix(rot)
        F[0:3, 3] = np.array(trans)

        # Convert ros message to python
        path = np.zeros((4, len(msg.poses)))
        path[3, :] = np.ones(len(msg.poses))
        for (i, pose_stamped) in enumerate(msg.poses):
            path[0, i] = pose_stamped.pose.position.x
            path[1, i] = pose_stamped.pose.position.y

       
        # Transform path to body frame
        path = np.dot(F, path)

        self.haptics.process_path(path)
        

    def mapping_callback(self, msg):
       

        #rospy.logdebug("mapping_callback()")

        # Map pose
        # save pose for mapping update
        t_map2body_mapping = [
            msg.pose.pose.position.x,
            msg.pose.pose.position.y,
            msg.pose.pose.position.z
        ]
        q_map2body_mapping = [
            msg.pose.pose.orientation.x,
            msg.pose.pose.orientation.y,
            msg.pose.pose.orientation.z,
            msg.pose.pose.orientation.w
        ]
        R_map2body_mapping = tf.transformations.quaternion_matrix(q_map2body_mapping)

        # lock: acquire
        self.mapping_lock.acquire(True)
        
        self.T_map2body_mapping = BuildXfm3D(R_map2body_mapping[:3,:3], t_map2body_mapping)
        self.mapping_msg = msg
        self.mapping_updated = True

        # rospy.logwarn(f"=========  mapping update  (time: {mapping_time})")
        # rospy.logwarn(f"T_map2body_mapping:  {self.T_map2body_mapping[:3,3]}  {tf.transformations.quaternion_from_matrix(self.T_map2body_mapping)}")
        # #rospy.logwarn(f"T_map2body:          {self.T_map2body[:3,3]}  {tf.transformations.quaternion_from_matrix(self.T_map2body)}")        

        # lock: release
        self.mapping_lock.release()

        # Landmarks
        if time.time() - self.landmark_update_time > 1/self.landmark_update_rate:                        
            # update landmark postions and selected landmark
            self.update_landmarks()
            self.landmark_update_time = time.time()

    
    def odom_callback(self, msg):
        
        #rospy.logdebug("odom_callback()")

        # save odom data to queue for matching to next mapping update time
        self.odom_queue.appendleft((msg.header.stamp.to_sec(), msg.pose.pose))

        # wait for mapping initialized
        # (don't run odom until after first mapping message rx'd)
        if self.mapping_msg is None:
            #rospy.logdebug("odom_callback: mapping not initialized")
            return

        # make local copies of data from last mapping update
        if self.mapping_updated:

            # lock: acquire
            self.mapping_lock.acquire(True)

            # create local copy for this callback so we don't need to lock as frequently
            # (i.e., so we don't have to lock outside this mapping_update condition)
            self.T_map2body_mapping_for_odom = np.copy(self.T_map2body_mapping)
            self.mapping_time = self.mapping_msg.header.stamp.to_sec()
            self.mapping_updated = False

            # lock: release
            self.mapping_lock.release()

            #rospy.logdebug(f"odom_callback: mapping updated (time: {self.mapping_time})")

        # find new odom message corresponding to new mapping time if needed
        if self.last_odom_mapping_time < self.mapping_time:

            #rospy.logdebug("odom_callback: find odom for mapping update")

            if len(self.odom_queue) == 0:
                rospy.logdebug(f"no odom msg in queue for mapping update time {self.mapping_time}")
                return

            # find odom message corresponding to the last mapping update
            q_item = None
            while len(self.odom_queue) > 0:
                q_time, q_pose = self.odom_queue.pop()
                if q_time >= self.mapping_time:
                    # add last item back to front of queue in case odom gets ahead of mapping
                    # we don't want to loop on the odom callback and continue removing messages
                    self.odom_queue.append((q_time, q_pose))
                    break
            if q_time < self.mapping_time or abs(q_time - self.mapping_time) > 0.05:
                # no odom match found
                # this can happen if an odom message is available but still in the ros queue
                # if this callback isn't being called frequent enough; so return without warning
                # to engage the callback again so the odom queue can refill
                #rospy.logwarn(f"no odom msg matches mapping update time {self.mapping_time}, closest odom time {q_time}, difference {q_time - self.mapping_time} seconds")
                return
            #rospy.logdebug(f"found odom msg {q_time} matching mapping update time {self.mapping_time}")

            # save odom pose corresponding to the last mapping update
            t_odom2body_mapping = [
                q_pose.position.x,
                q_pose.position.y,
                q_pose.position.z
            ]
            q_odom2body_mapping = [
                q_pose.orientation.x,
                q_pose.orientation.y,
                q_pose.orientation.z,
                q_pose.orientation.w
            ]
            R_odom2body_mapping = tf.transformations.quaternion_matrix(q_odom2body_mapping)
            self.T_odom2body_mapping = BuildXfm3D(R_odom2body_mapping[:3,:3], t_odom2body_mapping)
            self.T_body2odom_mapping = InverseXfm3D(self.T_odom2body_mapping)

            # rospy.logwarn(f"=========  odom mapping update  (time: {q_time})")
            # rospy.logwarn(f"T_map2body:          {self.T_map2body[:3,3]}  {tf.transformations.quaternion_from_matrix(self.T_map2body)}")
            # rospy.logwarn(f"T_map2body_mapping:  {self.T_map2body_mapping[:3,3]}  {tf.transformations.quaternion_from_matrix(self.T_map2body_mapping)}")
            # rospy.logwarn(f"T_odom2body_mapping: {self.T_odom2body_mapping[:3,3]}  {tf.transformations.quaternion_from_matrix(self.T_odom2body_mapping)}")

            self.last_odom_mapping_time = self.mapping_time


        # update map pose from odometry at the set odometry rate
        odom_time = msg.header.stamp.to_sec()
        if odom_time - self.last_feedback_update_time >= 1/self.odom_update_rate:

            #rospy.logdebug("odom_callback: update map pose")
            t_odom2body = [
                msg.pose.pose.position.x,
                msg.pose.pose.position.y,
                msg.pose.pose.position.z
            ]
            q_odom2body = [
                msg.pose.pose.orientation.x,
                msg.pose.pose.orientation.y,
                msg.pose.pose.orientation.z,
                msg.pose.pose.orientation.w
            ]
            R_odom2body = tf.transformations.quaternion_matrix(q_odom2body)
            R_odom2body = R_odom2body[:3,:3]
            T_odom2body = BuildXfm3D(R_odom2body, t_odom2body)        

            # use odometry to compute change in pose since the last mapping update
            # and apply the change in pose to update the current map pose estimate
            T_delta = np.matmul(T_odom2body, self.T_body2odom_mapping)
            self.T_map2body = np.matmul(T_delta, self.T_map2body_mapping_for_odom)

            # rospy.logwarn(f"=========  odom update  (time: {odom_time})")
            # rospy.logwarn(f"T_odom2body:         {T_odom2body[:3,3]}  {tf.transformations.quaternion_from_matrix(T_odom2body)}")
            # rospy.logwarn(f"T_odom2body_mapping: {self.T_odom2body_mapping[:3,3]}  {tf.transformations.quaternion_from_matrix(self.T_odom2body_mapping)}")
            # rospy.logwarn(f"T_delta:             {T_delta[:3,3]}  {tf.transformations.quaternion_from_matrix(T_delta)}")
            # rospy.logwarn(f"T_map2body:          {self.T_map2body[:3,3]}  {tf.transformations.quaternion_from_matrix(self.T_map2body)}")
            # rospy.logwarn(f"T_map2body_mapping:  {self.T_map2body_mapping[:3,3]}  {tf.transformations.quaternion_from_matrix(self.T_map2body_mapping)}")

            # update user feedback for landmarks
            self.update_user_feedback()

            self.last_feedback_update_time = odom_time

        #rospy.logdebug("odom_callback: done")


    def update_user_feedback(self):
        """
        Output landmark-based user feedback
        """

        # get body postiion and look direction relative to map
        body_pos_map, body_look_dir_map = self.get_body_location(self.T_map2body)
        
        # get landmark offsets in map frame
        #  specified as offset vector (x,y,z)
        landmark_offsets_map = []
        for landmark_location in self.landmark_locations:
            landmark_offset = np.subtract(landmark_location, body_pos_map)
            landmark_offsets_map.append(landmark_offset)

        haptics_landmark_offsets_map = []
        for landmark_location in self.haptics_landmark_locations:
            landmark_offset = np.subtract(landmark_location, body_pos_map)
            haptics_landmark_offsets_map.append(landmark_offset)

        # # debug
        # # compute landmark offsets in body frame
        # #  specified as (horiz_angle, vert_angle, distance)
        # landmark_offsets_body = self.compute_body_look_dir_offsets(body_look_dir_map, landmark_offsets_map)
        # if len(landmark_offsets_body) > 0:
        #     rospy.logdebug(f"user feedback landmark: {self.landmarks[0].landmarkId}  landmark_offset{landmark_offsets_body[0]}")
        # else:
        #     rospy.logdebug(f"user feedback landmark: none")

        #if path is enabled don't do:
        if self.haptics_enabled and not self.haptic_path and len(haptics_landmark_offsets_map) > 0:
            
            msg = HapticDriverData(body_look_dir_map, list(np.concatenate(haptics_landmark_offsets_map).flat))
            self.haptic_data_publisher.publish(msg)
            # self.haptics.process(body_look_dir_map, haptics_landmark_offsets_map)
        
        if self.audio_enabled and len(self.landmark_locations) > 0:
            driver_msg = DriverData()
            driver_msg.body_pos_map = list(body_pos_map)
            driver_msg.body_look_dir_map = list(body_look_dir_map)
            self.driver_data_publisher.publish(driver_msg)
            #self.audio.process(body_pos_map, body_look_dir_map, self.landmark_locations)
            pass

        if self.argus_enabled and len(landmark_offsets_map) > 0 and not self.override_feedback:
            
            
            msg = ArgusDriverData(body_look_dir_map, list(np.concatenate(landmark_offsets_map).flat))
            self.argus_data_publisher.publish(msg)

            # image = self.argus.process(body_look_dir_map, landmark_offsets_map)
            # visual_msg = self.cv_bridge.cv2_to_imgmsg(image, encoding="passthrough")
            # self.visual_publisher.publish(visual_msg)


    def compute_body_look_dir_offsets(self, body_look_dir_map, landmark_offsets_map):
        """
        Compute the offset between the body look direction and each offset vector 
        where the body look direction and offsets are given wrt the map frame.

            NOTE: this method implicitly assumes that the body frame is level with the map
                  frame about the roll (x - forward) axis, since we are only specifying the
                  body look direction and not the complete pose of the body frame

            return      list of offsets (horiz_angle, vert_angle, distance) where 
                            horiz_angle [-180, +180] (degrees)
                            vert_angle  [-180, +180] (degrees)
                            distance    (meters)
        """  
        landmark_offsets_body = []
        for offset in landmark_offsets_map:
            horiz_angle = self.angular_diff_horiz_deg(body_look_dir_map, offset)
            vert_angle = self.angular_diff_vert_deg(body_look_dir_map, offset)
            distance = 1
            distance = np.linalg.norm(offset)
            landmark_offsets_body.append((horiz_angle, vert_angle, distance))
        return landmark_offsets_body

    # handling service call to change settings
    def handle_update_settings_request(self, req):
    
        if req.request_settings:
            
            quick_response = UpdateSettingsResponse(
                self.override_feedback,
                self.haptics_enabled,
                self.argus_enabled,
                self.audio_enabled,
                self.haptics_update_rate,
                self.argus_horiz_fov,
                self.argus_vert_fov,
                self.visual_intensity,
                self.visual_background,
                self.visual_size,
                self.visual_blink_rate,
                self.landmark_visibility,
                self.haptic_path,
                self.haptics_invert_y,
                self.landmark_dist_thresh,
                self.speech_period
            )

            return quick_response
        
        self.override_feedback = req.override_feedback
        self.haptics_enabled = req.haptics
        self.argus_enabled = req.argus
        self.audio_enabled = req.audio
        self.haptics_update_rate = req.haptics_update_rate
        self.argus_horiz_fov = req.argus_horiz_fov
        self.argus_vert_fov = req.argus_vert_fov
        self.visual_intensity = req.visual_intensity
        self.visual_background = req.visual_background
        self.visual_size = req.visual_size
        self.visual_blink_rate = req.visual_blink_rate
        self.landmark_visibility = req.landmark_visibility
        self.haptic_path = req.haptic_path
        self.haptics_invert_y = req.haptics_invert_y
        self.landmark_dist_thresh = req.landmark_dist_thresh
        self.speech_period = req.speech_period        
        self.update_settings()

        update_settings_response = UpdateSettingsResponse(
        
            self.override_feedback,
            self.haptics_enabled,
            self.argus_enabled,
            self.audio_enabled,
            self.haptics_update_rate,
            self.argus_horiz_fov,
            self.argus_vert_fov,
            self.visual_intensity,
            self.visual_background,
            self.visual_size,
            self.visual_blink_rate,
            self.landmark_visibility,
            self.haptic_path,
            self.haptics_invert_y,
            self.landmark_dist_thresh,
            self.speech_period

        )

        return update_settings_response

    def update_settings(self):

        argus_settings_msg = ArgusSettings()
        argus_settings_msg.status = self.argus_enabled
        argus_settings_msg.horiz_fov = self.argus_horiz_fov
        argus_settings_msg.vert_fov = self.argus_vert_fov
        argus_settings_msg.visual_background = self.visual_background
        argus_settings_msg.visual_intensity = self.visual_intensity
        argus_settings_msg.visual_size = self.visual_size
        argus_settings_msg.blink_rate = self.visual_blink_rate

        haptics_settings_msg = HapticSettings()
        haptics_settings_msg.status = self.haptics_enabled
        haptics_settings_msg.invert_y = self.haptics_invert_y
        haptics_settings_msg.frequency = self.haptics_update_rate

        audio_settings_msg = AudioSettings()
        audio_settings_msg.status = self.audio_enabled
        audio_settings_msg.landmark_dist_thresh = self.landmark_dist_thresh
        audio_settings_msg.speech_period = self.speech_period

        self.visual_settings_publisher.publish(argus_settings_msg)
        self.haptic_settings_publisher.publish(haptics_settings_msg)
        self.audio_settings_publisher.publish(audio_settings_msg)
        

if __name__ == '__main__':
    # rospy.wait_for_service('/rtabmap/selected_landmarks')
    #rospy.wait_for_service('/rtabmap/landmarks_available')
    print("Landmarks are now available!")
    driver = LandmarkDriver()