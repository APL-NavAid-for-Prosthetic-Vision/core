#!/usr/bin/env python

# Python Imports
import numpy as np
from threading import Lock
from collections import deque
import time

# ROS Imports
import rospy
from cv_bridge import CvBridge
import tf
from tf.transformations import quaternion_matrix
from geometry_msgs.msg import PoseWithCovarianceStamped
from nav_msgs.msg import Odometry
from nav_msgs.msg import Path as NavPath

from rtabmap_ros.srv import LandmarksQuery, LandmarksQueryRequest, SelectedLandmarks, SelectedLandmarksRequest
from rtabmap_ros.msg import Landmark, RGBDSemanticDetection

#Custom Imports
from core.srv import UpdateSettings, UpdateSettingsResponse
from core.VisualFeedback import VisualFeedback
from core.HapticFeedback import HapticFeedback
from core.AudioFeedback import AudioFeedback

from core.utility import *
from core.get_cfg import *
from core.Implant import Implant

class CoreNode:
    def __init__(self):
        
        rospy.init_node('core_node', anonymous=False)
        self.cv_bridge = CvBridge()
        self.listener = tf.TransformListener()
        
        # user_cfg = get_user_cfg()
        # caminfo = get_caminfo()
        self.implant = Implant() 

        #------------------------------
        # dynamically updated settings
        self.override_visual_feedback = False
        self.enable_visual_feedback = False
        self.enable_haptic_feedback = True
        self.enable_audio_feedback = False

        self.visual_horiz_fov = self.implant.implant_fov_w
        self.visual_vert_fov = self.implant.implant_fov_h
        self.landmark_visibility = 'all'    # one of: {'all', 'selected'}
        self.landmark_dist_thresh = 1.0
        self.speech_period = 1.0
                
        self.visual_intensity = 255
        self.visual_background = 13
        self.visual_landmark_size = 1
        self.visual_blink_rate = 0

        self.haptic_update_rate = 6
        self.haptic_path = False
        self.haptics_invert_y = False
        #------------------------------
        
        self.visual_update_rate = 12
        self.audio_update_rate = 6
        
        self.visual_last_update_time = 0.0
        self.haptic_last_update_time = 0.0
        self.audio_last_update_time = 0.0

        self.visual_feedback = VisualFeedback()
        self.haptic_feedback = HapticFeedback()
        self.audio_feedback = AudioFeedback()


        self.landmark_update_rate = 1.0
        self.landmark_update_time = time.time()
        self.landmarks = []
        self.landmark_map_locations = []    # landmark locations in map coordinates
        
        self.selected_landmarks = []
        self.selected_landmark_map_locations = []

        self.path_lock = Lock()
        self.path = None
        self.path_last_update_time = 0.0
        self.path_max_update_interval = 2.0   # seconds; maximum time since last path update to continue sending path feedback
        
        self.mapping_lock = Lock()
        self.mapping_msg = None
        self.mapping_time = 0
        self.mapping_updated = False

        self.odom_update_rate = 20
        self.odom_queue = deque(maxlen=1000)
        self.last_odom_mapping_time = 0     # time of the odometry message matched to last mapping message
        self.last_odom_update_time = 0  # time of last user feedback update from odometry
        self.max_odom_mapping_time_difference = 0.05  # maximum time difference allowed between a paired odometry and mapping update

        # matrices for pose tracking
        self.T_map2body = None            # current map pose estimate (including updates from odometry)
        self.T_map2body_mapping = None    # map pose from last mapping update
        self.T_map2body_mapping_for_odom = None  # copy of map pose for odometry callback so we don't need to lock as frequently
        self.T_body2odom_last_mapping_update = None   # odometry pose from last mapping update

        
        # ROS services
        self.update_settings_service = rospy.Service('/core/update_settings', UpdateSettings, self.update_settings_request_callback)
        rospy.logwarn("REACHED UPDATE SERVICE")
        # ROS subscribers
        rospy.Subscriber("/rtabmap/localization_pose", PoseWithCovarianceStamped, self.mapping_callback, queue_size=1, buff_size=65536)
        rospy.Subscriber("/t265/odom/sample", Odometry, self.odom_callback, queue_size=1000, buff_size=500*1000*2)
        rospy.Subscriber("/republish/0_rrt_pre_smooth", NavPath, self.path_callback)
        rospy.Subscriber("/visual_processing_node/img_in", RGBDSemanticDetection, self.rgbds_callback)

        self.update_settings()
        
        #rospy.wait_for_service('/rtabmap/selected_landmarks')
        #rospy.wait_for_service('/rtabmap/landmarks_available')
        rospy.spin()


    # handling service call to change settings
    def update_settings_request_callback(self, req):
    
        if req.request_settings:
            quick_resp = self.get_update_settings_response()
            return quick_resp
        
        self.override_visual_feedback = req.override_visual_feedback
        self.enable_visual_feedback = req.enable_visual_feedback
        self.enable_haptic_feedback = req.enable_haptic_feedback
        self.enable_audio_feedback = req.enable_audio_feedback
        
        # self.visual_horiz_fov = req.visual_horiz_fov
        # self.visual_vert_fov = req.visual_vert_fov
        self.visual_intensity = req.visual_intensity
        self.visual_background = req.visual_background
        self.visual_landmark_size = req.visual_landmark_size
        self.visual_blink_rate = req.visual_blink_rate
        self.landmark_visibility = req.landmark_visibility

        self.haptic_update_rate = req.haptic_update_rate
        self.haptic_path = req.haptic_path
        self.haptics_invert_y = req.haptics_invert_y
        
        self.landmark_dist_thresh = req.landmark_dist_thresh
        self.speech_period = req.speech_period
        self.update_settings()

        resp = self.get_update_settings_response()
        return resp


    def update_settings(self):

        # Visual Settings
        # self.visual_feedback.horiz_fov = self.visual_horiz_fov
        # self.visual_feedback.vert_fov = self.visual_vert_fov
        self.visual_feedback.background_intensity = self.visual_background
        self.visual_feedback.visual_intensity = self.visual_intensity
        self.visual_feedback.landmark_size = self.visual_landmark_size
        self.visual_feedback.blink_rate = self.visual_blink_rate
        if self.visual_blink_rate == 0:
            self.visual_feedback.blink_enabled = False
        else:
            self.visual_feedback.blink_enabled = True

        # Haptic Settings
        self.haptic_feedback.invert_y = self.haptics_invert_y
        self.haptic_feedback.update_frequency = self.haptic_update_rate

        self.audio_feedback.dist_thresh = self.landmark_dist_thresh
        self.audio_feedback.speech_period = self.speech_period


    def get_update_settings_response(self):
            resp = UpdateSettingsResponse()
            resp.override_visual_feedback = self.override_visual_feedback
            resp.enable_visual_feedback = self.enable_visual_feedback
            resp.enable_haptic_feedback = self.enable_haptic_feedback
            resp.enable_audio_feedback = self.enable_audio_feedback
            resp.visual_horiz_fov = self.visual_horiz_fov
            resp.visual_vert_fov = self.visual_vert_fov
            resp.visual_intensity = self.visual_intensity
            resp.visual_background = self.visual_background
            resp.visual_landmark_size = self.visual_landmark_size
            resp.visual_blink_rate = self.visual_blink_rate
            resp.landmark_visibility = self.landmark_visibility
            resp.haptic_update_rate = self.haptic_update_rate
            resp.haptic_path = self.haptic_path
            resp.haptics_invert_y = self.haptics_invert_y
            resp.landmark_dist_thresh = self.landmark_dist_thresh
            resp.speech_period = self.speech_period
            return resp


    # Callback for RGB Depth Semantic images
    def rgbds_callback(self, msg):

        # Get depth image
        image = self.cv_bridge.imgmsg_to_cv2(msg.depth, desired_encoding="passthrough")
        
        # Process image
        image, objects = self.visual_processing.process(image)

        # Publish objects
        self.publish(msg.header, image, objects)

        # Get depth image
        image = self.cv_bridge.imgmsg_to_cv2(msg.depth, desired_encoding="passthrough")

        # Get rgb image
        rgb_image = self.cv_bridge.imgmsg_to_cv2(msg.rgb, desired_encoding="passthrough")
        gray_image = cv2.cvtColor(rgb_image, cv2.COLOR_BGR2GRAY)

        # TODO: replace this with service call (Nico to implement)
        # Get semantic mask
        # semanticImg = self.cv_bridge.imgmsg_to_cv2(msg.semantic_mask, desired_encoding="passthrough")
        # semanticMap = (msg.occupancyMapkeys, msg.occupancyMapObjectValue)
        semanticImg = None
        semanticMap = None

        # Process image
        image, objects = self.visual_processing.process(image, gray_image, semanticImg, semanticMap)

        # Publish objects
        self.publish(msg.header, image, objects)        

    def path_callback(self, msg):
        """
        Updates path from path planner
        """
        
        # Get TF tranform from world to cameras
        try:
            (trans,rot) = self.listener.lookupTransform('/device_base/base_link', '/world', rospy.Time(0))
        except (tf.LookupException, tf.ConnectivityException, tf.ExtrapolationException):
            rospy.ERROR("CoreNode: TF lookup failed")
            return

        F = quaternion_matrix(rot)
        F[0:3, 3] = np.array(trans)

        # Convert ros message to python
        path = np.zeros((4, len(msg.poses)))
        path[3, :] = np.ones(len(msg.poses))
        for (i, pose_stamped) in enumerate(msg.poses):
            path[0, i] = pose_stamped.pose.position.x
            path[1, i] = pose_stamped.pose.position.y
        
        # lock: acquire
        self.path_lock.acquire()

        # Transform path to body frame
        self.path = np.dot(F, path)
        self.path = self.path[0:3,:]
        self.path_last_update_time = rospy.get_time()

        # lock: release
        self.path_lock.release()
        

    def mapping_callback(self, msg):
        """
        Updates user orientation with last registration update from mapping
        Also updates landmark positions at the defined landmark update rate
        """
       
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
        if time.time() - self.landmark_update_time > 1.0/self.landmark_update_rate:                        
            # update landmark postions and selected landmark
            self.update_landmark_locations()
            self.landmark_update_time = time.time()

    
    def odom_callback(self, msg):
        """
        Updates user orientation and calls update function for user feedback
        """
        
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

            # create local copy of mapping data for this callback so we don't need to lock as frequently
            self.T_map2body_mapping_for_odom = np.copy(self.T_map2body_mapping)
            self.mapping_time = self.mapping_msg.header.stamp.to_sec()
            self.mapping_updated = False

            # lock: release
            self.mapping_lock.release()
            #rospy.logdebug(f"odom_callback: mapping updated (time: {self.mapping_time})")

        # find odom message corresponding to new mapping time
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
            if q_time < self.mapping_time or abs(q_time - self.mapping_time) > self.max_odom_mapping_time_difference:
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
            self.T_odom2body_last_mapping_update = BuildXfm3D(R_odom2body_mapping[:3,:3], t_odom2body_mapping)
            self.T_body2odom_last_mapping_update = InverseXfm3D(self.T_odom2body_last_mapping_update)

            # rospy.logwarn(f"=========  odom mapping update  (time: {q_time})")
            # rospy.logwarn(f"T_map2body:          {self.T_map2body[:3,3]}  {tf.transformations.quaternion_from_matrix(self.T_map2body)}")
            # rospy.logwarn(f"T_map2body_mapping:  {self.T_map2body_mapping[:3,3]}  {tf.transformations.quaternion_from_matrix(self.T_map2body_mapping)}")
            # rospy.logwarn(f"T_odom2body_last_mapping_update: {self.T_odom2body_last_mapping_update[:3,3]}  {tf.transformations.quaternion_from_matrix(self.T_odom2body_last_mapping_update)}")

            self.last_odom_mapping_time = self.mapping_time


        # update pose from odometry at the set odometry rate
        odom_time = msg.header.stamp.to_sec()
        if odom_time - self.last_odom_update_time >= 1.0/self.odom_update_rate:

            #rospy.logdebug("odom_callback: update map pose")
            self.last_odom_update_time = odom_time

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
            T_odom2body = BuildXfm3D(R_odom2body[:3,:3], t_odom2body)        

            # use odometry to compute change in pose since the last mapping update
            # and apply the change in pose to update the current map pose estimate
            T_delta = np.matmul(T_odom2body, self.T_body2odom_last_mapping_update)
            self.T_map2body = np.matmul(T_delta, self.T_map2body_mapping_for_odom)

            # rospy.logwarn(f"=========  odom update  (time: {odom_time})")
            # rospy.logwarn(f"T_odom2body:         {T_odom2body[:3,3]}  {tf.transformations.quaternion_from_matrix(T_odom2body)}")
            # rospy.logwarn(f"T_odom2body_last_mapping_update: {self.T_odom2body_last_mapping_update[:3,3]}  {tf.transformations.quaternion_from_matrix(self.T_odom2body_last_mapping_update)}")
            # rospy.logwarn(f"T_delta:             {T_delta[:3,3]}  {tf.transformations.quaternion_from_matrix(T_delta)}")
            # rospy.logwarn(f"T_map2body:          {self.T_map2body[:3,3]}  {tf.transformations.quaternion_from_matrix(self.T_map2body)}")
            # rospy.logwarn(f"T_map2body_mapping:  {self.T_map2body_mapping[:3,3]}  {tf.transformations.quaternion_from_matrix(self.T_map2body_mapping)}")

            # update user feedback
            self.update_user_feedback()


    def update_landmark_locations(self):

        # query landmarks from mapping
        try:
            # all landmarks
            query_service = rospy.ServiceProxy('/rtabmap/landmarks_available', LandmarksQuery)
            resp1 = query_service(LandmarksQueryRequest(False, 20.0))
            self.landmarks = resp1.landmarks

            # selected landmarks
            query_service = rospy.ServiceProxy('/rtabmap/selected_landmarks', SelectedLandmarks)
            resp2 = query_service(SelectedLandmarksRequest(True))
            self.selected_landmarks = resp2.landmarks

        except rospy.ServiceException as e:
            rospy.ERROR("Service call failed: %s"%e)
            return

        # update map locations for all landmarks
        self.landmark_map_locations = []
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

            self.landmark_map_locations.append(landmark_location_map)

        # update map locations for selected landmarks
        self.selected_landmark_map_locations = []
        for landmark in self.selected_landmarks:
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

            self.selected_landmark_map_locations.append(landmark_location_map)
        return


    def update_user_feedback(self):
        """
        Update user feedback for visual, haptics, and audio
        """
        self.cur_time = rospy.get_time()
        self.update_path_feedback()
        self.update_landmark_feedback()


    def update_path_feedback(self):
        if not self.enable_haptic_feedback or not self.haptic_path:
            return
        # lock: acquire
        self.path_lock.acquire()

        # copy dynamic path variables
        path = self.path
        path_last_update_time = self.path_last_update_time

        # lock: release
        self.path_lock.release()

        # check that path is being actively updated
        if self.cur_time - path_last_update_time > self.path_max_update_interval:
            rospy.logwarn(f"CoreNode: last path update occurred {self.cur_time - path_last_update_time} seconds ago, skipping path-based user feedback")
            return

        # haptics
        if self.enable_haptic_feedback and self.haptic_path:
            # limit update rate to the haptic update period
            if self.cur_time - self.haptic_last_update_time > 1.0/self.haptic_update_rate:
                self.haptic_last_update_time = self.cur_time
                self.haptic_feedback.process_path(path)


    def update_landmark_feedback(self):

        # get body position and look direction relative to map
        body_pos_map, body_look_dir_map = self.get_body_position_look_direction(self.T_map2body)
        
        # get landmark offsets in map frame
        #  specified as offset vector (x,y,z)
        landmark_offsets_map = []
        for landmark_location in self.landmark_map_locations:
            landmark_offset = np.subtract(landmark_location, body_pos_map)
            landmark_offsets_map.append(landmark_offset)
        selected_landmark_offsets_map = []
        for landmark_location in self.selected_landmark_map_locations:
            landmark_offset = np.subtract(landmark_location, body_pos_map)
            selected_landmark_offsets_map.append(landmark_offset)

        # haptics
        if self.enable_haptic_feedback and not self.haptic_path:
            if len(selected_landmark_offsets_map) > 0:
                # limit update rate to the haptic update period
                if self.cur_time - self.haptic_last_update_time > 1.0/self.haptic_update_rate:
                    self.haptic_last_update_time = self.cur_time                
                    self.haptic_feedback.process_landmarks(body_look_dir_map, selected_landmark_offsets_map)
        
        # audio
        if self.enable_audio_feedback:
            if len(self.landmark_map_locations) > 0:
                # limit update rate to the audio update period
                
                self.audio_last_update_time = self.cur_time      
                self.audio_feedback.process_landmarks(body_pos_map, body_look_dir_map, self.landmarks)

        # visual
        if self.enable_visual_feedback and not self.override_visual_feedback:
            
            if self.landmark_visibility == 'all':
                tmp_landmark_offsets_map = landmark_offsets_map
            elif self.landmark_visibility == 'selected':
                tmp_landmark_offsets_map = selected_landmark_offsets_map
            elif self.landmark_visibility == 'none':
                return
            else:
                rospy.logerr('CoreNode: invalid landmark visibility setting')
                return


            if len(tmp_landmark_offsets_map) > 0:
                # limit update rate to the audio update period
                
                
                self.visual_last_update_time = self.cur_time      
                self.visual_feedback.process_landmarks(body_look_dir_map, tmp_landmark_offsets_map)


    def get_body_position_look_direction(self, Tnew2body):
        """
        Get body position and look direction in new coordinate frame
        where look direction is along the x-axis in the body frame
        """

        # extract translation
        body_pos = Tnew2body[:3,3]
        body_look_dir = Tnew2body[:3,:3].dot(np.array((1,0,0)))
        return body_pos, body_look_dir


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


if __name__ == '__main__':
    #rospy.wait_for_service('/rtabmap/selected_landmarks')
    #rospy.wait_for_service('/rtabmap/landmarks_available')

    core = CoreNode()