#!/usr/bin/env python

# Python Imports
from os import O_SYNC
import numpy as np
from threading import Lock
from collections import deque
import time
from typing import List
from math import sqrt
import cv2

# ROS Imports
import rospy
from cv_bridge import CvBridge
import tf
from tf.transformations import quaternion_matrix
from geometry_msgs.msg import PoseWithCovarianceStamped, PoseStamped, Point
from std_msgs.msg import Int32, Empty as EmptyMsg
from nav_msgs.msg import Odometry
from nav_msgs.msg import Path
from std_msgs.msg import Bool as BoolMsg
from ugv_msgs.msg import Goal, Goals, GoalStatus

# custom imports
from rtabmap_ros.srv import LandmarksQuery, LandmarksQueryRequest, SelectedLandmarks, SelectedLandmarksRequest
from rtabmap_ros.msg import Landmark, Landmarks, RGBDSemanticDetection, ObstacleData
from rviz_plugin_waypoint_selector.msg import Waypoints, Waypoint
from core.srv import GUISettings, GUISettingsRequest, GUISettingsResponse, TactorIndexFunctions, TactorIndexFunctionsResponse
from core.msg import StringArray
from core import utility
from std_srvs.srv import SetBool, SetBoolRequest, SetBoolResponse, Trigger, TriggerRequest, TriggerResponse, Empty, EmptyRequest, EmptyResponse
from core.VisualFeedback import VisualMode, VisualFeedback
from core.HapticFeedback import HapticMode, HapticFeedback
from core.AudioFeedback import AudioMode, AudioFeedback
from core.Implant import Implant
from core.AppCfg import AppCfg


class NavGoal:
    def __init__(self, map_location: np.ndarray, name: str) -> None:
        self.location = map_location
        self.name = name


class CoreNode:

    def __init__(self):
        
        rospy.init_node('core_node', anonymous=False)
        self.cv_bridge = CvBridge()
        self.listener = tf.TransformListener()

        self.implant = Implant() 
        self.cfg = AppCfg()

        # state information and processing routines for user feedback
        self.visual = VisualFeedback()
        self.haptic = HapticFeedback()
        self.audio = AudioFeedback()

        # dynamic settings

        # landmarks
        self.landmark_visibility = 'Selected'    # one of: {'All', 'Selected', 'None'}
        self.landmark_shape = 'Point' #one of: {'Pillar', 'Point'}
        
        # nav goals
        self.goal_type = 'Waypoints'
        self.goal_visibility = True    # one of: {True, False}
        self.goal_shape = 'Point' #one of: {'Pillar', 'Point'}

        self.map_always_update = True #start with rtabmap localization map_always_update to be True/False
        self.is_navigating = False

        
        # static settings
        self.landmark_update_period = 1.0   # seconds
        self.odom_update_rate = 20
        self.max_odom_mapping_time_difference = 0.05  # maximum time difference allowed between a paired odometry and mapping update
        self.path_max_update_interval = 2.0   # seconds; maximum time since last path update to continue sending path feedback

        # state parameters
        self.haptic_last_update_time = 0.0
        self.audio_last_update_time = 0.0
        # landmarks
        self.landmark_update_time = time.time()
        self.landmarks = []
        self.landmark_map_locations = []    # landmark locations in map coordinates        
        self.selected_landmark_id = None
        # waypoints
        self.waypoints = []
        self.current_waypoint_index = -1
        # gui goal coordinate
        self.gui_goal_coordinate = Point()
        # nav goals
        self.nav_goals = []
        self.nav_goal_idx = -1
        self.last_pub_nav_goal = None
        # path planning
        self.path_lock = Lock()
        self.path = None
        self.path_last_update_time = None
        self.path_segment_length_time = 0
        self.path_seg_length = 0 
        self.seg_length_fixed_change = 0.3
        self.path_announce_time = 0
        
        self.mapping_lock = Lock()
        self.mapping_msg = None
        self.mapping_time = 0
        self.mapping_updated = False

        self.odom_queue = deque(maxlen=1000)
        self.last_odom_mapping_time = 0     # time of the odometry message matched to last mapping message
        self.last_odom_update_time = 0  # time of last user feedback update from odometry

        # matrices for pose tracking
        self.T_map2body = None            # current map pose estimate (including updates from odometry)
        self.T_map2body_mapping = None    # map pose from last mapping update
        self.T_map2body_mapping_for_odom = None  # copy of map pose for odometry callback so we don't need to lock as frequently
        self.T_body2odom_last_mapping_update = None   # odometry pose from last mapping update

        # ROS services
        self.update_settings_service = rospy.Service('/core/gui_settings', GUISettings, self.gui_settings_request_callback)
        self.tactor_index_function_service = rospy.Service('/core/tactor_index_functions', TactorIndexFunctions, self.tactor_index_functions_request_callback)

        # ROS publishers
        # gui
        self.pub_gui_goal_coord = rospy.Publisher("/core/set_goal_coordinate", Point, queue_size=1)
        self.pub_gui_waypoints = rospy.Publisher("/core/set_waypoints", Waypoints, queue_size=1)
        self.pub_gui_landmarks = rospy.Publisher("/core/set_landmarks", Landmarks, queue_size=1)
        self.pub_rviz_waypoints = rospy.Publisher("/rviz_plugin_waypoint_selector/set_waypoints", Waypoints, queue_size=1)
        self.pub_clear_rviz_waypoints = rospy.Publisher("/rviz_plugin_waypoint_selector/clear_waypoints", EmptyMsg, queue_size=1)
        # path planner
        self.pub_ugv_launch = rospy.Publisher("/ugv/launch", BoolMsg, queue_size=1)
        self.pub_ugv_pause = rospy.Publisher("/ugv/pause", BoolMsg, queue_size=1)
        self.pub_ugv_goal = rospy.Publisher("/device_base/goal", Goal, queue_size=1)
        self.pub_trajectory = rospy.Publisher("/republish/0_rrt_pre_smooth", Path, queue_size=1)
        #self.pub_trajectory = rospy.Publisher("/device_base/traj_vis", Path, queue_size=1)
        #self.pub_plan = rospy.Publisher("/ugv/plan", BoolMsg, queue._size=1)
        #self.pub_goal_status = rospy.Publisher("/ugv/goal_status", GoalStatus, queue_size=1)
        #self.pub_ugv_goals = rospy.Publisher("/goal_manager/goals", Goals, queue_size=1)
        #rospy.wait_for_service('/rtabmap/selected_landmarks')
        #rospy.wait_for_service('/rtabmap/landmarks_available')

        # ROS subscribers
        rospy.Subscriber("/rtabmap/localization_pose", PoseWithCovarianceStamped, self.mapping_callback, queue_size=1, buff_size=65536)
        rospy.Subscriber("/t265/odom/sample", Odometry, self.odom_callback, queue_size=1000, buff_size=500*1000*2)
        rospy.Subscriber("/republish/0_rrt_pre_smooth", Path, self.path_callback, queue_size=1)
        rospy.Subscriber("/rtabmap/rgbd_semantic_detection_msg", RGBDSemanticDetection, self.rgbds_callback, queue_size=1, buff_size=12*1024*1024)
        rospy.Subscriber("/rtabmap/obstacle_data", ObstacleData, self.obstacle_data_callback, queue_size=1, buff_size=20*1024*1024)
        rospy.Subscriber("/rviz_plugin_waypoint_selector/rviz_waypoints", Waypoints, self.rviz_waypoints_callback, queue_size=1)
        # gui
        rospy.Subscriber("/core_gui/set_goal_coordinate", Point, self.set_goal_coordinate_callback, queue_size=1)
        rospy.Subscriber("/core_gui/set_waypoints", Waypoints, self.set_waypoints_callback, queue_size=1)
        rospy.Subscriber("/core_gui/add_landmarks_to_waypoints", StringArray, self.add_landmarks_to_waypoints_callback)
        rospy.Subscriber("/core_gui/set_selected_landmark", Int32, self.set_selected_landmark_callback, queue_size=1)
        # path planner
        rospy.Subscriber("/ugv/goal_status", GoalStatus, self.ugv_goal_status_callback)

        # Call ROS services
        # setting this won't work unless we wait for ROS service to be available 
        #rospy.wait_for_service('/rtabmap/map_always_update')
        #self.map_always_update = self.update_map_always_update()
        self.update_map_always_update(self.map_always_update)

        rospy.spin()


    ### GUI Callbacks

    def tactor_index_functions_request_callback(self, req: TactorIndexFunctions):
        """
        ROS service callback to handle request for haptic tactor index functions
        (typically called by GUI)
        """
        resp = TactorIndexFunctionsResponse()
        
        app_cfg = self.cfg.get_app_cfg()
        resp.tactor_index_functions = app_cfg['haptic']['tactor_index_functions']
        return resp


    def gui_settings_request_callback(self, req: GUISettingsRequest):
        """
        Handle ROS service to apply new settings from GUI
        """
    
        #rospy.logwarn(f"\n\n==============\nGUI Settings Request\n{req}")

        if req.request_settings:
            quick_resp = self.build_gui_settings_response()
            return quick_resp

        # goal control
        if self.goal_type != req.goal_type:
            self.goal_type = req.goal_type
            self.update_nav_goal()
        else:
            self.goal_type = req.goal_type
        self.goal_visibility = req.goal_visibility
        self.goal_shape = req.goal_shape        
        self.visual.goal_size = req.goal_size
        self.visual.goal_scaling = req.goal_scaling
        self.visual.goal_blink_enable = req.goal_blink_enable
        self.visual.goal_blink_rate = req.goal_blink_rate

        # landmark control
        self.landmark_visibility = req.landmark_visibility
        self.landmark_shape = req.landmark_shape
        self.visual.landmark_size = req.landmark_size
        self.visual.landmark_scaling = req.landmark_scaling
        self.visual.landmark_blink_enable = req.landmark_blink_enable
        self.visual.landmark_blink_rate = req.landmark_blink_rate

        # visual settings
        self.visual.setEnableFeedback(req.visual_enable)
        self.visual.enable_override = req.visual_override
        if req.visual_mode == "Argus":
            self.visual.mode = VisualMode.ARGUS
        elif req.visual_mode == "Obstacle":
            self.visual.mode = VisualMode.OBSTACLE
        elif req.visual_mode == "Landmark":
            self.visual.mode = VisualMode.LANDMARK
        elif req.visual_mode == "Depth":
            self.visual.mode = VisualMode.DEPTH      
        elif req.visual_mode == "Passthrough":
            self.visual.mode = VisualMode.PASSTHROUGH
        else:
            rospy.logerr("Invalid visual_mode, mode not changed!")
        self.visual.foreground_intensity = req.visual_foreground_intensity
        self.visual.background_intensity = req.visual_background_intensity
        self.visual.max_depth = req.visual_max_depth
        
        # haptic settings
        self.haptic.enable_feedback = req.haptic_enable
        if req.haptic_mode == "Path":
            self.haptic.mode = HapticMode.PATH
        elif req.haptic_mode == "Landmark":
            self.haptic.mode = HapticMode.LANDMARK
        else:
            rospy.logerr("Invalid haptic_mode; mode not changed!")    
        self.haptic.invert_y = req.haptic_invert_y
        self.haptic.feedback_update_rate = req.haptic_pulse_rate

        # audio settings
        self.audio.enable_feedback = req.audio_enable
        if req.audio_mode == "Obstacle":
            self.audio.mode = AudioMode.OBSTACLE
        elif req.audio_mode == "Landmark":
            self.audio.mode = AudioMode.LANDMARK
        else:
            rospy.logerr("Invalid audio_mode; mode not changed!")    
        self.audio.dist_threshold = req.audio_distance_threshold
        self.audio.speech_period = req.audio_speech_period

        # mapping control
        self.update_map_always_update(req.map_always_update)

        # nav control
        self.update_nav_goal()
        if req.is_navigating and not self.is_navigating:
            self.start_navigation()
        elif not req.is_navigating and self.is_navigating:
            self.stop_navigation()
        
        return self.build_gui_settings_response()


    def build_gui_settings_response(self):
        """
        Build response message to ROS service callback to modify dynamic application settings;
        Returns the current application settings
        """
        resp = GUISettingsResponse()

        # goal control
        resp.goal_type = self.goal_type
        resp.goal_visibility = self.goal_visibility
        resp.goal_shape = self.goal_shape
        resp.goal_size = self.visual.goal_size
        resp.goal_scaling = self.visual.goal_scaling
        resp.goal_blink_enable = self.visual.goal_blink_enable
        resp.goal_blink_rate = self.visual.goal_blink_rate

        # landmark control
        resp.landmark_visibility = self.landmark_visibility
        resp.landmark_shape = self.landmark_shape
        resp.landmark_size = self.visual.landmark_size
        resp.landmark_scaling = self.visual.landmark_scaling
        resp.landmark_blink_enable = self.visual.landmark_blink_enable
        resp.landmark_blink_rate = self.visual.landmark_blink_rate

        # visual settings
        resp.visual_override = self.visual.enable_override
        resp.visual_enable = self.visual.enable_feedback
        if self.visual.mode is VisualMode.ARGUS:
            resp.visual_mode = "Argus"
        elif self.visual.mode is VisualMode.OBSTACLE:
            resp.visual_mode = "Obstacle"
        elif self.visual.mode is VisualMode.LANDMARK:
            resp.visual_mode = "Landmark"
        elif self.visual.mode is VisualMode.DEPTH:
            resp.visual_mode = "Depth"
        elif self.visual.mode is VisualMode.PASSTHROUGH:
            resp.visual_mode = "Passthrough"
        else: assert(False)
        resp.visual_foreground_intensity = self.visual.foreground_intensity
        resp.visual_background_intensity = self.visual.background_intensity
        resp.visual_max_depth = self.visual.max_depth

        # haptic settings
        resp.haptic_enable = self.haptic.enable_feedback
        if self.haptic.mode is HapticMode.PATH:
            resp.haptic_mode = "Path"
        elif self.haptic.mode is HapticMode.LANDMARK:
            resp.haptic_mode = "Landmark"
        else: assert(False)
        resp.haptic_pulse_rate = self.haptic.feedback_update_rate
        resp.haptic_invert_y = self.haptic.invert_y

        # audio settings
        resp.audio_enable = self.audio.enable_feedback
        if self.audio.mode is AudioMode.OBSTACLE:
            resp.audio_mode = "Obstacle"
        elif self.audio.mode is AudioMode.LANDMARK:
            resp.audio_mode = "Landmark"
        else: assert(False)
        resp.audio_distance_threshold = self.audio.dist_threshold
        resp.audio_speech_period = self.audio.speech_period

        # mapping control
        resp.map_always_update = self.map_always_update
        resp.is_navigating = self.is_navigating

        #rospy.logwarn(f"\n\nGUI Settings Response\n{resp}")

        return resp


    def update_map_always_update(self, setting: bool = None):

        if setting == None:
            try:
                update_map_query = rospy.ServiceProxy('/rtabmap/get_map_always_update', Trigger)
                resp = update_map_query(TriggerRequest())
                return resp.success
            except:
                rospy.logerr("rtabmap get always update service call failed: %s"%e)
                return False

        try:
            update_map_query = rospy.ServiceProxy('/rtabmap/map_always_update', SetBool)
            resp =  update_map_query(SetBoolRequest(setting))
            self.map_always_update = resp.success
        except rospy.ServiceException as e:
            rospy.logerr("rtabmap always update service call failed: %s"%e)
            return


    def set_goal_coordinate_callback(self, msg: Point):

        self.gui_goal_coordinate = msg

        if self.goal_type == "Coordinate":
            self.update_nav_goal()


    def set_selected_landmark_callback(self, msg: Int32):

        if msg.data <= 0:
            self.selected_landmark_id = None
        else:
            self.selected_landmark_id = msg.data

        if self.goal_type == "Landmark":
            self.update_nav_goal()


    def set_waypoints_callback(self, msg: Waypoints):
        """
        Set waypoints from GUI
        """
        #rospy.loginfo(f"nav_goal_idx\n{msg}")

        waypoints = msg.waypoints
        self.update_waypoint_list_with_landmark_positions(waypoints)
        
        self.waypoints = waypoints
        self.current_waypoint_index = msg.current_waypoint_index

        # update visualizations
        self.publish_gui_waypoints()
        self.publish_nav_goals_visualization()

        if self.goal_type == "Waypoint":
            self.update_nav_goal()


    def add_landmarks_to_waypoints_callback(self, msg: StringArray):
        
        #rospy.loginfo(f"add_landmarks_to_waypoints_callback\n{msg}")

        # add the specified landmark ids to waypoints
        for landmark_name in msg.data:
            id = int(landmark_name.split("_")[1])
            landmark = self.get_landmark_by_id(id)
            if landmark is None:
                rospy.logerr(f"Landmark {landmark_name} not found for adding to waypoints")
                continue
            else:
                wpt = Waypoint()
                wpt.position = Point(
                    landmark.landmarkPose_WorldCoords.translation.x, 
                    landmark.landmarkPose_WorldCoords.translation.y, 
                    landmark.landmarkPose_WorldCoords.translation.z
                )
                wpt.name = landmark_name
                self.waypoints.append(wpt)
        self.publish_gui_waypoints()

        if self.goal_type == "Waypoint":
            self.update_nav_goal()        


    def rviz_waypoints_callback(self, msg: Waypoints):
        """
        Set waypoints from RVIZ as the new nav goals
        """

        waypoints = msg.waypoints
        self.update_waypoint_list_with_landmark_positions(waypoints)
        self.waypoints = waypoints
            
        # publish updates
        self.publish_gui_waypoints()

        if self.goal_type == "Waypoint":
            self.update_nav_goal()


    def rgbds_callback(self, msg: RGBDSemanticDetection):
        """
        Callback for RGB Depth Semantic images
        """

        #
        # Mode: LANDMARK
        #       
        #       This mode is handled by update_user_feedback() rather than here since it 
        #       generates a purely synthetic image that is not dependent on the camera input
        #

        #rospy.logdebug("rgbds_callback()")

        # Mode: ARGUS
        if self.visual.mode is VisualMode.ARGUS:

            # get image
            rgbImg = self.cv_bridge.imgmsg_to_cv2(msg.rgb, desired_encoding="passthrough")
            # run Argus pipeline
            self.visual.process_argus_filter(rgbImg)

        # # Mode: OBSTACLE
        # elif self.visual.mode is VisualMode.OBSTACLE:
        #     # get images
        #     depthImg = self.cv_bridge.imgmsg_to_cv2(msg.depth, desired_encoding="passthrough")
        #     semanticImg = self.cv_bridge.imgmsg_to_cv2(msg.semantic_mask, desired_encoding="passthrough")
        #     # run image pipeline
        #     self.visual.process_obstacle_filter(depthImg, semanticImg)

        # Mode: DEPTH
        elif self.visual.mode is VisualMode.DEPTH:

            # get image
            depthImg = self.cv_bridge.imgmsg_to_cv2(msg.depth, desired_encoding="passthrough")
            # run image pipeline
            self.visual.process_depth_filter(depthImg)

        # Mode: PASSTHROUGH
        elif self.visual.mode is VisualMode.PASSTHROUGH:
            # get image
            rgbImg = self.cv_bridge.imgmsg_to_cv2(msg.rgb, desired_encoding="passthrough")
            # run image pipeline
            self.visual.process_passthrough(rgbImg)


    def obstacle_data_callback(self, msg):

        # Mode: OBSTACLE
        if self.visual.mode is VisualMode.OBSTACLE:
            self.visual.process_obstacle_filter2(msg)


    def path_callback(self, msg):
        """
        Updates path from path planner
        """

        # Get TF tranform from base_link to world coordinates
        try:
            (trans,rot) = self.listener.lookupTransform('/device_base/base_link', '/world', rospy.Time(0))
        except (tf.LookupException, tf.ConnectivityException, tf.ExtrapolationException):
            rospy.logerr("CoreNode: TF lookup failed")
            return

        # extract path from message
        # a path msg from nav control will always have at least 2 poses:
        #   [0] - your current position
        #   [1] - the first waypoint
        #
        # a path msg with only 1 pose is used to clear to the path
        # trajectory on rviz and should not be processed for user feedback
        if len(msg.poses) <= 1:
            path = None
        else:   
            path = np.zeros((3, len(msg.poses)))
            for (i, pose_stamped) in enumerate(msg.poses):
                path[0, i] = pose_stamped.pose.position.x
                path[1, i] = pose_stamped.pose.position.y

        # lock: acquire
        self.path_lock.acquire()

        self.path = path # path[0:3,:]
        self.path_last_update_time = rospy.get_time()

        # lock: release
        self.path_lock.release()


    def mapping_callback(self, msg):
        """
        Updates user orientation with last registration update from mapping
        Also updates landmark positions at the defined landmark update rate
        """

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
        
        self.T_map2body_mapping = utility.buildXfm3D(R_map2body_mapping[:3,:3], t_map2body_mapping)
        self.mapping_msg = msg
        self.mapping_updated = True

        # rospy.logwarn(f"=========  mapping update  (time: {mapping_time})")
        # rospy.logwarn(f"T_map2body_mapping:  {self.T_map2body_mapping[:3,3]}  {tf.transformations.quaternion_from_matrix(self.T_map2body_mapping)}")
        # #rospy.logwarn(f"T_map2body:          {self.T_map2body[:3,3]}  {tf.transformations.quaternion_from_matrix(self.T_map2body)}")        

        # lock: release
        self.mapping_lock.release()

        # Landmarks
        if time.time() - self.landmark_update_time > self.landmark_update_period:                        
            # update landmark postions and selected landmark
            self.update_landmark_map_locations()
            self.landmark_update_time = time.time()


    def update_landmark_map_locations(self):
        """
        Query the map for all landmarks and update the map location stored
        for each landmark
        """

        # query landmarks from mapping
        try:
            # all landmarks
            query_service = rospy.ServiceProxy('/rtabmap/landmarks_available', LandmarksQuery)           
            resp1 = query_service(LandmarksQueryRequest(False, 20.0))
        
            self.landmarks = resp1.landmarks

            landmarks_msg = Landmarks()
            landmarks_msg.landmarks = self.landmarks
            self.pub_gui_landmarks.publish(landmarks_msg)

        except rospy.ServiceException as e:
            rospy.logerr("Service call failed: %s"%e)
            return
    
        # update map locations for all landmarks
        self.landmark_map_locations = []
        for landmark in self.landmarks:
            landmark_location_map = np.array([
                landmark.landmarkPose_WorldCoords.translation.x,
                landmark.landmarkPose_WorldCoords.translation.y,
                landmark.landmarkPose_WorldCoords.translation.z])
            self.landmark_map_locations.append(landmark_location_map)

        # update landmark positions in waypoints
        self.update_waypoint_list_with_landmark_positions(self.waypoints)
        
        # update landmark positions in nav goals
        if self.goal_type == "Waypoint":
            self.nav_goals = self.waypoints
            self.publish_gui_waypoints()
            self.publish_nav_goals_visualization()
        elif self.goal_type == "Landmark" and self.get_selected_landmark() is not None:
            self.nav_goals = [self.landmark_to_waypoint(self.get_selected_landmark())]
            self.publish_nav_goals_visualization()
        
        # publish new nav goal to nav controller if position has changed by a sizable amount
        # from the last published goal
        if self.is_navigating:
            new_nav_goal = self.get_nav_goal()
            if self.last_pub_nav_goal is not None and new_nav_goal is not None:
                nav_change = sqrt(
                    (self.last_pub_nav_goal.position.x - new_nav_goal.position.x)**2 + 
                    (self.last_pub_nav_goal.position.y - new_nav_goal.position.y)**2 + 
                    (self.last_pub_nav_goal.position.z - new_nav_goal.position.z)**2
                )
                if nav_change > 0.3:
                    self.publish_ugv_goal()
            else:
                self.publish_ugv_goal()


    def odom_callback(self, msg):
        """
        Updates user orientation and calls update function for user feedback
        """

        # save odom data to queue for matching to next mapping update time
        self.odom_queue.appendleft((msg.header.stamp.to_sec(), msg.pose.pose))

        # wait for mapping to initialize
        # (don't run odom until after first mapping message rx'd)
        if self.mapping_msg is None:
            #rospy.logdebug("odom_callback: mapping not initialized")
            return

        # copy data from last mapping update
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

        # find odom message corresponding to the last mapping update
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
                # to engage the callback again and read the next message held in queue
                #rospy.logwarn(f"no odom msg matches mapping update time {self.mapping_time}, closest odom time {q_time}, difference {q_time - self.mapping_time} seconds")
                return
            #rospy.logdebug(f"found odom msg {q_time} matching mapping update time {self.mapping_time}")

            # store odom pose corresponding to the last mapping update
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
            self.T_odom2body_last_mapping_update = utility.buildXfm3D(R_odom2body_mapping[:3,:3], t_odom2body_mapping)
            self.T_body2odom_last_mapping_update = utility.invertXfm3D(self.T_odom2body_last_mapping_update)

            # rospy.logwarn(f"=========  odom mapping update  (time: {q_time})")
            # rospy.logwarn(f"T_map2body:          {self.T_map2body[:3,3]}  {tf.transformations.quaternion_from_matrix(self.T_map2body)}")
            # rospy.logwarn(f"T_map2body_mapping:  {self.T_map2body_mapping[:3,3]}  {tf.transformations.quaternion_from_matrix(self.T_map2body_mapping)}")
            # rospy.logwarn(f"T_odom2body_last_mapping_update: {self.T_odom2body_last_mapping_update[:3,3]}  {tf.transformations.quaternion_from_matrix(self.T_odom2body_last_mapping_update)}")

            self.last_odom_mapping_time = self.mapping_time


        # apply incremental pose update from odometry and propogate the new pose 
        # to user feedback routines at the odometry update rate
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
            T_odom2body = utility.buildXfm3D(R_odom2body[:3,:3], t_odom2body)        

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


    def publish_gui_waypoints(self):
        """
        Publish waypoints to GUI
        """
        msg = Waypoints()
        msg.waypoints = self.waypoints
        msg.current_waypoint_index = self.current_waypoint_index
        self.pub_gui_waypoints.publish(msg)


    def publish_gui_goal_coord(self):
        
        msg = Point()

        # publish the active goal
        if self.nav_goal_idx >= 0 and self.nav_goal_idx < len(self.nav_goals):
            msg = self.nav_goals[self.nav_goal_idx].position

        # publish zero goal point if no active goal
        self.pub_gui_goal_coord.publish(msg)


    def publish_rviz_goals(self):

        msg = Waypoints()
        msg.waypoints = self.nav_goals
        msg.current_waypoint_index = self.nav_goal_idx

        self.pub_rviz_waypoints.publish(msg)


    def publish_nav_goals_visualization(self):
        """
        Publish updated nav goals for visualization
        """
        self.publish_gui_goal_coord()
        self.publish_rviz_goals()


    def publish_ugv_goal(self):
        """
        Publish next nav goal to ugv controller
        """

        if self.nav_goal_idx >= 0 and self.nav_goal_idx < len(self.nav_goals):
            if self.nav_goals[self.nav_goal_idx] is None:
                return

            goal = Goal()
            goal.target_id = self.nav_goals[self.nav_goal_idx].name
            goal.pose.pose.position = self.nav_goals[self.nav_goal_idx].position
            # orientation must be set to a valid quaternion to prevent RTK from
            # crashing, even though orientation in this case is unused
            goal.pose.pose.orientation.x = 0
            goal.pose.pose.orientation.y = 0
            goal.pose.pose.orientation.z = 0
            goal.pose.pose.orientation.w = 1
            goal.is2D = True
            #goal.pause_time = 1.0

            rospy.logwarn(f"CoreNode::publish_ugv_goal\n{goal}")

            self.pub_ugv_goal.publish(goal)
            #rospy.loginfo(f"publish_ugv_goal\n{goal}")

            self.last_pub_nav_goal = self.nav_goals[self.nav_goal_idx]


    def publish_stop_ugv_goal(self):
        """
        Tell UGV controller to stop navigating
        """
        goal = Goal()
        goal.target_id = "-1"
        goal.is2D = True

        rospy.logwarn(f"CoreNode::publish_stop_ugv_goal\n{goal}")

        self.pub_ugv_goal.publish(goal)
        self.last_pub_nav_goal = None

        #rospy.loginfo(f"publish_stop_ugv_goal\n{goal}")


    def publish_clear_trajectory(self):
        msg = Path()
        msg.header.frame_id = 'world'
        #pose = PoseStamped()
        #pose.header.frame_id = 'world'
        
        rospy.logwarn(f"CoreNode::publish_clear_trajectory\n{msg}")
        self.pub_trajectory.publish(msg)


    def ugv_goal_status_callback(self, msg: GoalStatus):

        rospy.logwarn(f"CoreNode::ugv_goal_status_callback...\n{msg}")

        if msg.status == msg.COMPLETE or \
                msg.status == msg.MOVED_GOAL_COMPLETE:
            
            # move to next goal
            self.nav_goal_idx += 1
            if self.goal_type == "Waypoint":
                self.current_waypoint_index += 1
                self.publish_gui_waypoints()

            if self.nav_goal_idx < len(self.nav_goals):
                rospy.logwarn(f"   ...moving to next goal")

                self.update_nav_goal()
            else:

                rospy.logwarn(f"   ...final goal reached")
                self.final_goal_reached()

        elif msg.status == msg.FAILURE:
            rospy.logerr("ugv goal status returned FAILURE condition")
        
        elif msg.status == msg.MOVED_GOAL:
            rospy.logwarn(f"   ...MOVED_GOAL (pass)")
            pass


    def update_nav_goal(self):

        # was_navigating = self.is_navigating
        # if self.is_navigating:
        #     self.stop_navigation()

        if self.goal_type == "Waypoint":
            self.nav_goals = self.waypoints
            self.nav_goal_idx = self.current_waypoint_index

        elif self.goal_type == "Landmark":
            selected_landmark = self.get_selected_landmark()
            if selected_landmark is not None:
                self.nav_goals = [self.landmark_to_waypoint(selected_landmark)]
                self.nav_goal_idx = 0
            else:
                self.clear_nav_goals()
        
        elif self.goal_type == "Coordinate":
            goal = Waypoint()
            goal.position = self.gui_goal_coordinate
            goal.name = "coordinate"
            self.nav_goals = [goal]
            self.nav_goal_idx = 0

        elif self.goal_type == "None":
            self.clear_nav_goals()
            self.stop_navigation()

        # update nav goal visualization
        self.publish_nav_goals_visualization()

        # update nav goal controller
        if self.is_navigating:
            self.publish_ugv_goal()

        # # update nav goal controller
        # if was_navigating:
        #     self.start_navigation()


    def get_nav_goal(self) -> Waypoint:

        if self.nav_goal_idx < 0 or self.nav_goal_idx >= len(self.nav_goals):
            return None
        else:
            return self.nav_goals[self.nav_goal_idx]


    def clear_nav_goals(self):
        self.nav_goals = []
        self.nav_goal_idx = -1


    def final_goal_reached(self):
        self.haptic.play_goal_pattern()
        self.audio.play_goal_audio()
        
        self.stop_navigation()
        # self.is_navigating = False
        # self.publish_nav_goals_visualization()
        # self.publish_clear_trajectory()
        

    def start_navigation(self):
        """
        Starts/continues navigation based on the current goal index
        """

        if len(self.nav_goals) == 0:
            rospy.logwarn("There are no navigation goals")
            return
        elif self.nav_goal_idx >= len(self.nav_goals):
            rospy.logwarn("All navigation goals have been completed")
            return

        if self.nav_goal_idx == -1:
            self.nav_goal_idx = 0                   # auto-select the first goal
            self.publish_nav_goals_visualization()  # update nav goal visualization

        # send current goal to nav controller
        self.publish_ugv_goal()

        # launch nav controller
        self.pub_ugv_launch.publish(BoolMsg(True))
        self.is_navigating = True


    def stop_navigation(self):
        """
        Clears all ugv goals and stops navigation, keeping the current goal index
        """

        self.is_navigating = False
        self.publish_stop_ugv_goal()
        self.publish_nav_goals_visualization()
        self.publish_clear_trajectory()


    def get_selected_landmark(self):

        if self.selected_landmark_id is not None:
            for landmark in self.landmarks:
                if landmark.landmarkId == self.selected_landmark_id:
                    return landmark
        return None


    def get_landmark_by_id(self, id):

        for landmark in self.landmarks:
            if landmark.landmarkId == id:
                return landmark
        return None


    def update_waypoint_list_with_landmark_positions(self, waypoints: List[Waypoint]):

        for waypoint in waypoints:
            if waypoint.name.startswith('landmark_'): 
                # find the landmark corresponding to this waypoint
                try:
                    landmark_id = int(waypoint.name.split("_")[1])
                except ValueError:
                    rospy.logwarn(f"Waypoints list contains a landmark with invalid landmark id: {waypoint.name}")
                else:
                    landmark = self.get_landmark_by_id(landmark_id)
                    if landmark is None:
                        rospy.logwarn(f"Waypoint {waypoint.name} not found among landmarks")
                    else:
                        # change the waypoint position to the last tracked position for this landmark
                        waypoint.position = Point(
                            landmark.landmarkPose_WorldCoords.translation.x, 
                            landmark.landmarkPose_WorldCoords.translation.y, 
                            landmark.landmarkPose_WorldCoords.translation.z
                        )


    def update_user_feedback(self):
        """
        Update user feedback for visual, haptic, and audio
        """
        self.cur_time = rospy.get_time()
        self.update_path_feedback()
        self.update_landmark_feedback()


    def update_path_feedback(self):

        if not self.path_last_update_time:
            return
            
        if self.path is None:
            #rospy.logwarn("There are currently no paths to follow")
            return  

        # lock: acquire
        self.path_lock.acquire()

        # copy path values asynchronously modified by other routines
        path = np.copy(self.path)
        path_last_update_time = self.path_last_update_time
        # lock: release
        self.path_lock.release()

        body_pos_map, body_look_dir_map = self.get_body_position_look_direction(self.T_map2body)

        # check that path was recently updated
        if self.cur_time - path_last_update_time > self.path_max_update_interval:
            # this condition is not an error as it will regularly occur if path goal is not set
            # but we should not keep sending path guidance in this case
            rospy.logdebug(f"CoreNode: last path update occurred {self.cur_time - path_last_update_time} seconds ago, skipping path-based user feedback since path was not recently updated")
            return

        path_seg_length = self.audio.get_segment_length(path)
        if abs(self.path_seg_length - path_seg_length) > self.seg_length_fixed_change:
            self.path_seg_length = path_seg_length
            self.audio.announce_path(path, self.T_map2body[:3, 3])
            self.path_announce_time = time.time()
        
        if time.time() - self.path_segment_length_time > self.audio.speech_segment_length_period:
            self.path_segment_length_time = time.time()
            self.audio.announce_segment_length(path_seg_length, self.T_map2body[:3, 3])
    
        if time.time() - self.path_announce_time > 5:
            self.path_announce_time = time.time()
            self.audio.announce_path(path, self.T_map2body[:3, 3])

        #goal_reached = self.check_goal_reached(thresh=0.6) 
        # if goal_reached:
        #     goal_satus_msg = GoalStatus(target_id=self.current_goal.target_id, status=GoalStatus.COMPLETE)
        #     self.pub_goal_status.publish(goal_satus_msg)
        #     self.path = None
        #     if self.nav_goal_idx == len(self.nav_goals) - 1:
        #         self.haptic.play_goal_pattern()
        #         self.audio.play_goal_audio()
        #     self.nav_goal_idx += 1
        #     self.publish_nav_goals_visualization()
        #     return

        # haptic
        if self.haptic.enable_feedback and self.haptic.mode is HapticMode.PATH:

            # limit update rate to the haptic update period
            if self.cur_time - self.haptic_last_update_time > 1.0/self.haptic.feedback_update_rate:
                self.haptic_last_update_time = self.cur_time
                self.haptic.process_path(path, body_pos_map, body_look_dir_map)


    # def check_goal_reached(self, thresh= 0.10):
    #     curr_pos_x_y = self.T_map2body[0:2, 3]
    #     current_goal_pose = np.array([self.current_goal.pose.pose.position.x, self.current_goal.pose.pose.position.y]) 

    #     dir_to_end_goal= current_goal_pose - curr_pos_x_y
    #     dist = np.linalg.norm(dir_to_end_goal)
    #     if dist <= thresh:
    #         return True
    #     else:
    #         return False
        

    def update_landmark_feedback(self):

        # get body position and look direction relative to map
        body_pos_map, body_look_dir_map = self.get_body_position_look_direction(self.T_map2body)
        
        # get landmark offsets in map frame
        # specified as offset vector (x,y,z)
        landmark_offsets_map = []
        landmark_distances_map = []
        for i, landmark_location in enumerate(self.landmark_map_locations):
            landmark_offset = np.subtract(landmark_location, body_pos_map)
            landmark_offsets_map.append(landmark_offset)
            landmark_distances_map.append(np.linalg.norm(landmark_offset))
        
        # selected landmark
        selected_landmark_offsets_map = []
        selected_landmark_distances_map = []
        if self.selected_landmark_id is not None:
            # find selected landmark in landmark list
            for i, landmark in enumerate(self.landmarks):
                if landmark.landmarkId == self.selected_landmark_id:
                    landmark_location = self.landmark_map_locations[i]
                    landmark_offset = np.subtract(landmark_location, body_pos_map)
                    selected_landmark_offsets_map.append(landmark_offset)
                    selected_landmark_distances_map.append(np.linalg.norm(landmark_offset))

            # handle selected landmark not found condition
            if len(selected_landmark_offsets_map) == 0:
                rospy.logwarn(f"CoreNode: selected landmark does not exist in landmarks list (selected landmark id {self.selected_landmark_id}, resetting selected landmark to None")
                self.selected_landmark_id = None

        # visual
        if self.visual.enable_feedback and not self.visual.enable_override:

            if self.visual.mode is VisualMode.LANDMARK:
                # select visible landmarks
                if self.landmark_visibility == 'All':
                    tmp_landmark_offsets_map = landmark_offsets_map
                    tmp_landmark_distances_map = landmark_distances_map
                elif self.landmark_visibility == 'Selected':
                    tmp_landmark_offsets_map = selected_landmark_offsets_map
                    tmp_landmark_distances_map = selected_landmark_distances_map
                elif self.landmark_visibility == 'None':
                    tmp_landmark_offsets_map = []
                    tmp_landmark_distances_map = []
                else: assert(False)
                
                self.visual.process_landmarks(body_look_dir_map, tmp_landmark_offsets_map, tmp_landmark_distances_map, [self.landmark_shape])

        # haptic
        if self.haptic.enable_feedback:
            if self.haptic.mode is HapticMode.LANDMARK:
                if len(selected_landmark_offsets_map) > 0:
                    # limit update rate to the haptic update period
                    if self.cur_time - self.haptic_last_update_time > 1.0/self.haptic.feedback_update_rate:
                        self.haptic_last_update_time = self.cur_time                
                        self.haptic.process_landmarks(body_look_dir_map, selected_landmark_offsets_map)
            elif self.haptic.mode is HapticMode.PATH:
                pass

        # audio
        if self.audio.enable_feedback:
            if len(self.landmark_map_locations) > 0:
                # limit update rate to the audio update period
                if self.cur_time - self.audio_last_update_time > 1.0/self.audio.feedback_update_rate:
                    self.audio_last_update_time = self.cur_time      
                    self.audio.process_landmarks(body_pos_map, body_look_dir_map, self.landmarks)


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


    def landmark_to_waypoint(self, landmark):

        waypoint = Waypoint()
        waypoint.position.x = landmark.landmarkPose.translation.x
        waypoint.position.y = landmark.landmarkPose.translation.y
        waypoint.position.z = landmark.landmarkPose.translation.z
        waypoint.name = f"landmark_{landmark.landmarkId}"
        return waypoint


if __name__ == '__main__':
    #rospy.wait_for_service('/rtabmap/selected_landmarks')
    #rospy.wait_for_service('/rtabmap/landmarks_available')

    core = CoreNode()