#!/usr/bin/env python

# Python Imports
import os
import numpy as np
from threading import Lock, Thread
from collections import deque
import time
from typing import List
from math import sqrt
import copy
import cv2
import yaml
import os.path as os_path
import yaml
from datetime import datetime

# ROS Imports
import rospy
from cv_bridge import CvBridge
import tf
from geometry_msgs.msg import PoseWithCovarianceStamped, PoseStamped, Point
from std_msgs.msg import Int32, String, Empty as EmptyMsg
from nav_msgs.msg import Odometry, Path
from std_msgs.msg import Bool as BoolMsg
from ugv_msgs.msg import Goal, Goals, GoalStatus
from sensor_msgs.msg import Image
from geometry_msgs.msg import Transform
import roslaunch
import rosnode

# Local Imports
from rtabmap_ros.srv import LandmarksQuery, LandmarksQueryRequest, SelectedLandmarks, SelectedLandmarksRequest, \
    BaseToCamTransform, BaseToCamTransformRequest, \
    LandmarksInsert, LandmarksInsertRequest, LandmarksInsertResponse, \
    LandmarksRemove, LandmarksRemoveRequest, LandmarksRemoveResponse
from rtabmap_ros.msg import Landmark, Landmarks, RGBDSemanticDetection, ObstacleFrameData, MapManagerStats, ObstaclesLocalMap #, TrackedVisibilityPt, TrackedVisibilityPts
from rviz_plugin_waypoint_selector.msg import Waypoints, Waypoint
from core.srv import GUISettings, GUISettingsRequest, GUISettingsResponse, TactorIndexFunctions, TactorIndexFunctionsResponse, NavGoals, NavGoalsResponse, NavGoalsRequest
from core.msg import VRSettings, NavStats
from std_msgs.msg import Bool
from std_srvs.srv import SetBool, SetBoolRequest, SetBoolResponse, Trigger, TriggerRequest, TriggerResponse, Empty, EmptyRequest, EmptyResponse
from core import utility
from core.VisionFeedback import VisionMode, VisionFeedback
from core.HapticFeedback import HapticMode, HapticFeedback
from core.AudioFeedback import AudioFeedback
from core.StimROI import StimROI
from core.VR import VR
from core.AppCfg import AppCfg
from core.RosbagRecorder import RosbagRecorder



class CoreNode:

    def __init__(self):

        rospy.init_node('core_node', anonymous=False)

        self.cv_bridge = CvBridge()
        self.listener = tf.TransformListener()

        self.cfg = AppCfg()
        self.app_cfg = self.cfg.get_app_cfg()
        self.user_cfg = self.cfg.get_user_cfg()

        # create stim image object here and pass by reference to member objects
        # so that updates to stim image parameters propogate throughout the application
        self.stimROI = StimROI()
        self.vr = VR()

        # feedback objects
        # contain state information and processing routines for user feedback
        self.vision = VisionFeedback(self.stimROI)
        self.haptic = HapticFeedback()
        self.audio = AudioFeedback()
        
        ## Rosbag recorder object
        self.rosbagRecorder = RosbagRecorder(self.app_cfg["rosbag_recorder"]) 

        # dynamic settings
        # feedback
        self.feedback_enable = False
        self.publish_debug_images = False
        self.publish_obstacle_map = True
        # navigation
        self.goal_type = 'Waypoint' #one of: {'Waypoint','Landmark','Coordinate','None'}
        self.goal_straight_path_override = False    # when true, user feedback is overridden to follow
                                                    # a straight path to the next nav goal rather than the path computed
                                                    # by the path planner; this can be useful for edge cases such as
                                                    # moving through narrow doorways if the path planner doesn't want
                                                    # to go through the doorway, such as due to noise that could make the doorway
                                                    # appear untraversible, etc.
        # mapping
        self.map_always_update = True # start with rtabmap localization map_always_update to be True/False
        self.is_map_closed = False    # only trigger when rtabmap has been closed

        # static settings
        # update rates
        self.landmark_update_period = 1.0   # seconds
        self.max_odom_mapping_time_difference = 0.05  # maximum time difference allowed between a paired odometry and mapping update
        self.path_plan_max_update_interval = 2.0   # seconds; maximum time since last path update to continue sending path feedback
        #self.odom_update_rate = 20
        # default search directories
        #  Note: these values are referenced externally
        project_root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
        
        # TODO: revert to dynamic settings below
        self.default_gui_preset_file_dir = "/home/slamr01/workspace/catkin_ws/src/core/cfg/gui_presets"
        self.default_landmark_load_dir = "/home/slamr01/workspace/catkin_ws/src/core/cfg/landmarks"
        self.default_waypoint_load_dir = "/home/slamr01/workspace/catkin_ws/src/core/cfg/waypoints"
        #self.default_gui_preset_file_dir = os.path.join(project_root_dir, self.app_cfg["app"]["default_gui_preset_file_dir"])
        #self.default_landmark_load_dir = os.path.join(project_root_dir, self.app_cfg["app"]["default_landmark_load_dir"])
        #self.default_waypoint_load_dir = os.path.join(project_root_dir, self.app_cfg["app"]["default_waypoint_load_dir"])

        # state parameters
        # feedback
        self.haptic_last_update_time = 0.0
        self.audio_last_update_time = 0.0
        # landmarks
        self.landmarks_lock = Lock()
        self.landmark_update_time = time.time()
        self.landmarks = []     
        self.selected_landmark_id = None
        # waypoints
        self.waypoints_lock = Lock()
        self.waypoints = []
        self.current_waypoint_index = -1
        # gui goal coordinate
        self.gui_goal_coordinate_lock = Lock()
        self.gui_goal_coordinate = Point()
        # navigation
        self.is_navigating = False
        self.nav_goals_lock = Lock()
        self.nav_goals = []
        self.nav_goal_idx = -1
        self.last_pub_nav_goal_lock = Lock()
        self.last_pub_nav_goal = None
        self.vision_final_goal_reached = False
        # nav stats
        # these statistics begin when the system is navigating and user feedback is enabled
        self.is_nav_recording = False
        self.nav_recording_start_time = None
        self.nav_recording_start_pose = None
        self.traversed_path_lock = Lock()
        self.traversed_path = None
        self.traversed_path_last_update_time = None
        self.traversed_path_update_interval = 1.0  # seconds
        # path planning
        self.path_plan_lock = Lock()
        self.path_plan = None
        self.path_plan_last_update_time = None
        # path planner restart utility
        # (didn't work, unused)
        self.restart_path_planner_flag_lock = Lock()
        self.restart_path_planner_flag = False
        # local obstacles
        self.local_obstacles_lock = Lock()
        self.local_obstacles_map_2d = None
        self.local_obstacles_map_grid_cols = None
        self.local_obstacles_map_grid_rows = None
        self.local_obstacles_map_grid_resolution_per_meter = None
        # visibility tracking
        self.tracked_visibility_pts = []
        # mapping
        self.mapping_msg = None
        self.mapping_lock = Lock()
        self.gnd_height_lock = Lock()
        self.gnd_reference_height = 0
        self.T_map2body_mapping = None    # map pose from last mapping update
        # --------------
        # global copies of mapping variables to be used ONLY within the odometry callback;
        # since odometry is a high rate callback, having these dedicated-use class variables 
        # will minimize the number of lock and copy operations within odometry since
        # no other thread should ever access these variables
        self.mapping_time_for_odom = 0
        self.mapping_updated_for_odom = False
        self.T_map2body_mapping_for_odom = None
        # ---------------
        # odometry
        self.odom_queue = deque(maxlen=1000)            # queue for synchronizing odometry with mapping updates
        self.T_body2odom_last_mapping_update = None     # odometry pose matched to last mapping update
        self.last_odom_mapping_time = 0  # time of the odometry message matched to last mapping message
        #self.last_odom_update_time = 0   # time of last user feedback update from odometry
        # pose tracking
        self.rgbd_odom_time_offset = 0  # (seconds) latency difference between rgbd and odom input streams
        self.Tmap2body_queue_rgbd = deque(maxlen=1000)  # queue for synchronizing pose with rgbd sensor input
        self.Tmap2body_queue_rgbd_lock = Lock()
        self.T_map2body_lock = Lock()
        #  ----------------------
        #  DO NOT ACCESS THESE DIRECTLY -- USE GETTER METHODS
        self.T_map2body = None  # (locked access) current map pose estimate (including updates from odometry)
        self.T_body2cam = None  # (static) transformation from camera to body frame
        self.T_cam2body = None  # (static) transformation from body to camera frame
        #  ----------------------


        # ROS publishers
        # gui
        self.pub_set_gui_settings = rospy.Publisher('/core/set_gui_settings', GUISettingsResponse, queue_size=1)
        self.pub_goal_coord_to_gui = rospy.Publisher("/core/set_goal_coordinate", Point, queue_size=1)
        self.pub_waypoints_to_gui = rospy.Publisher("/core/set_waypoints", Waypoints, queue_size=1)
        self.pub_landmarks_to_gui = rospy.Publisher("/core/set_landmarks", Landmarks, queue_size=1)
        self.pub_rviz_waypoints = rospy.Publisher("/rviz_plugin_waypoint_selector/set_waypoints", Waypoints, queue_size=1)
        self.pub_clear_rviz_waypoints = rospy.Publisher("/rviz_plugin_waypoint_selector/clear_waypoints", EmptyMsg, queue_size=1)
        # path planner
        self.pub_ugv_launch = rospy.Publisher("/ugv/launch", BoolMsg, queue_size=1)
        self.pub_ugv_pause = rospy.Publisher("/ugv/pause", BoolMsg, queue_size=1)
        self.pub_ugv_goal = rospy.Publisher("/device_base/goal", Goal, queue_size=1)
        self.pub_trajectory = rospy.Publisher("/republish/0_rrt_pre_smooth", Path, queue_size=1)
        # other
        self.pub_vr_settings = rospy.Publisher("/vr/set_settings", VRSettings, queue_size=1)
        # debug
        self.pub_debug_img_1 = rospy.Publisher("/vis/core/debug_image1", Image, queue_size=1)
        self.pub_debug_img_1_count = 0
        #self.pub_trajectory = rospy.Publisher("/device_base/traj_vis", Path, queue_size=1)
        #self.pub_plan = rospy.Publisher("/ugv/plan", BoolMsg, queue._size=1)
        #self.pub_goal_status = rospy.Publisher("/ugv/goal_status", GoalStatus, queue_size=1)
        #self.pub_ugv_goals = rospy.Publisher("/goal_manager/goals", Goals, queue_size=1)
        #rospy.wait_for_service('/rtabmap/selected_landmarks')
        #rospy.wait_for_service('/rtabmap/landmarks_available')
        # nav
        self.pub_nav_starts_signal = rospy.Publisher("/core/nav_starts", EmptyMsg, queue_size=1)
        self.pub_nav_stops_signal = rospy.Publisher("/core/nav_stops", EmptyMsg, queue_size=1)
        self.pub_nav_final_goal_reached_signal = rospy.Publisher("/core/nav_final_goal_reached", EmptyMsg, queue_size=1)
        self.pub_traversed_path = rospy.Publisher("/core/nav_traversed_path", Path, queue_size=1)
        self.pub_nav_stats = rospy.Publisher("/core/nav_stats", NavStats, queue_size=1)

        # wait for external services to be available
        while not rospy.is_shutdown():
            try:
                rospy.wait_for_service("/rtabmap/baseToCam_Transform", timeout=10)
                break # exit loop since service is online
            except rospy.ROSInterruptException as e:
                # handle case when wait is interrupted
                rospy.loginfo("ROS Interrupt recieved while waiting for service, exiting node ")
                break # exit loop
            except rospy.ROSException as e:
                rospy.logerr("service call not available: %s"%e)
                break # exit loop

        # ROS subscribers
        rospy.Subscriber("/rtabmap/localization_pose", PoseWithCovarianceStamped, self.mapping_callback, queue_size=1, buff_size=65536)
        rospy.Subscriber("/t265/odom/sample", Odometry, self.odom_callback, queue_size=1000, buff_size=500*1000*2)
        rospy.Subscriber("/republish/0_rrt_pre_smooth", Path, self.path_callback, queue_size=1)
        rospy.Subscriber("/rtabmap/rgbd_semantic_detection_msg", RGBDSemanticDetection, self.rgbds_callback, queue_size=1, buff_size=12*1024*1024)
        rospy.Subscriber("/rtabmap/obstacle_frame_data", ObstacleFrameData, self.obstacle_frame_data_callback, queue_size=1, buff_size=20*1024*1024)
        rospy.Subscriber("/rviz_plugin_waypoint_selector/rviz_waypoints", Waypoints, self.rviz_waypoints_callback, queue_size=1)
        rospy.Subscriber("/rtabmap/obstacles_local_map", ObstaclesLocalMap, self.obstacles_local_map_callback, queue_size=1)
        rospy.Subscriber("/rtabmap/map_manager_stats", MapManagerStats, self.ground_height_callback, queue_size=1)
        #rospy.Subscriber("rtabmap/object_of_interest_map", TrackedVisibilityPts, self.tracked_visibility_pts_callback, queue_size=1)
        # gui
        rospy.Subscriber("/core_gui/set_goal_coordinate", Point, self.set_goal_coordinate_callback, queue_size=1)
        rospy.Subscriber("/core_gui/set_waypoints", Waypoints, self.set_waypoints_callback, queue_size=1)
        rospy.Subscriber("/core_gui/add_landmarks_to_waypoints", Int32, self.add_landmark_to_waypoints_callback)
        rospy.Subscriber("/core_gui/set_selected_landmark_id", Int32, self.set_selected_landmark_callback, queue_size=1)
        rospy.Subscriber("/core_gui/remove_all_landmarks", EmptyMsg, self.remove_all_landmarks_from_map_callback, queue_size=1)
        rospy.Subscriber("/core_gui/set_landmarks_size", Landmarks, self.set_landmarks_size_callback, queue_size=1)
        rospy.Subscriber('/core_gui/show_obstacle_map', Bool, self.show_obstacle_map_callback, queue_size=1)
        rospy.Subscriber("/core_gui/load_landmarks_from_file", String, self.gui_load_landmarks_from_file_callback, queue_size=1)
        rospy.Subscriber("/core_gui/load_waypoints_from_file", String, self.gui_load_waypoints_from_file_callback, queue_size=1)
        rospy.Subscriber("/core_gui/save_waypoints_to_file", String, self.gui_save_waypoints_to_file_callback, queue_size=1)
        # path planner
        rospy.Subscriber("/ugv/goal_status", GoalStatus, self.ugv_goal_status_callback)
        # Couldn't get on-demand launch of the path planner to work consistently
        #rospy.Subscriber("/core_gui/restart_path_planner", EmptyMsg, self.restart_path_planner_callback, queue_size=1)

        # ROS clients
        self.srv_landmarks_insert_topic = "rtabmap/landmarks_insert"
        self.srv_landmarks_remove_topic = "rtabmap/landmarks_remove"
        self.proxy_landmarks_insert = rospy.ServiceProxy(self.srv_landmarks_insert_topic, LandmarksInsert)
        self.proxy_landmarks_remove = rospy.ServiceProxy(self.srv_landmarks_remove_topic, LandmarksRemove)
        
        # ROS services
        self.gui_settings_service = rospy.Service('/core/gui_settings', GUISettings, self.gui_settings_request_callback)
        self.tactor_index_function_service = rospy.Service('/core/indexed_tactor_functions', TactorIndexFunctions, self.tactor_index_functions_request_callback)
        self.get_nav_goals_service = rospy.Service('/core/get_nav_goals', NavGoals, self.get_nav_goals_callback)
        self.set_vision_override_service = rospy.Service('/core/set_vision_override', SetBool, self.set_vision_override_callback)
        #self.trackedVisibilityPtsUpdateSrv_ = rospy.Service("objects_of_interest_map_update", &MapsManager::setTrackedVisibilityPts, this);

        # initialize VR settings
        self.pub_vr_settings.publish(self.vr.get_vr_settings_msg())

        # Call ROS services
        # setting this won't work unless we wait for ROS service to be available 
        #rospy.wait_for_service('/rtabmap/map_always_update')
        #self.map_always_update = self.update_map_always_update()
        self.update_map_always_update(self.map_always_update)

        # Auxiliary threads
        self.haptic_feedback_thread_rate_hz = 20
        self.audio_feedback_thread_rate_hz = 10
                
        self.haptic_feedback_thread = Thread(target=self.run_haptic_feedback_thread)
        self.haptic_feedback_thread.start()

        self.audio_feedback_thread = Thread(target=self.run_audio_feedback_thread)
        self.audio_feedback_thread.start()


    def shutdown(self):
        self.haptic_feedback_thread.join()
        self.audio_feedback_thread.join()

        # close rosbag recorder if still recording
        self.rosbagRecorder.stop()


    ### Auxiliary Thread Routines

    def run_haptic_feedback_thread(self):
        """
        Continuously update haptic feedback
        """

        while not rospy.is_shutdown():
            self.update_haptic_feedback()
            rospy.sleep(1.0/self.haptic_feedback_thread_rate_hz)


    def run_audio_feedback_thread(self):
        """
        Continuously update audio feedback
        """

        while not rospy.is_shutdown():
            self.update_audio_feedback()
            rospy.sleep(1.0/self.audio_feedback_thread_rate_hz)


    # Support Routines for Auxiliary Threads

    def update_haptic_feedback(self):
        """
        Update haptic feedback
        """

        if not self.feedback_enable or not self.haptic.enable_feedback:
            return
        
        current_time = rospy.get_time()

        # limit feedback rate
        if current_time - self.haptic_last_update_time < 1.0/self.haptic.feedback_update_rate:
            return

        self.update_haptic_feedback_path(current_time)
        self.update_haptic_feedback_landmarks(current_time)


    def update_haptic_feedback_path(self, current_time):
        """
        Process haptic feedback for path following
        """

        if self.is_navigating and self.haptic.mode is HapticMode.PATH:
            
            # get current path to destination
            path_plan, path_plan_last_update_time = self.get_path_for_feedback()
            if path_plan is None:
                return

            # check that path was recently updated
            if current_time - path_plan_last_update_time > self.path_plan_max_update_interval:
                # this condition is not an error as it will regularly occur if path goal is not set
                # but we should not keep sending path guidance in this case
                rospy.logdebug(f"CoreNode: last path update occurred {current_time - path_plan_last_update_time} seconds ago, skipping path-based user feedback since path was not recently updated")
                return

            # get local copy of map to body transform
            T_map2body = self.get_T_map2body()
            if T_map2body is None:
                return

            # get body position and look direction relative to map
            body_pos_map, body_look_dir_map = self.get_body_position_look_direction(T_map2body)

            # run haptic feedback
            self.haptic.process_path(path_plan, body_pos_map, body_look_dir_map)
            self.haptic_last_update_time = current_time

            # goal_reached = self.check_goal_reached(thresh=0.6) 
            # if goal_reached:
            #     goal_satus_msg = GoalStatus(target_id=self.current_goal.target_id, status=GoalStatus.COMPLETE)
            #     self.pub_goal_status.publish(goal_satus_msg)
            #     self.path_plan = None
            #     if self.nav_goal_idx == len(self.nav_goals) - 1:
            #         self.haptic.play_goal_pattern()
            #         self.audio.play_goal_audio()
            #     self.nav_goal_idx += 1
            #     self.publish_nav_goals_visualization()
            #     return


    def update_haptic_feedback_landmarks(self, current_time):
        """
        Process haptic feedback for landmark localization
        """

        if self.haptic.mode is HapticMode.LANDMARK:

            # check that landmarks exist
            if len(selected_landmark_offsets_map) == 0:
                return

            # get local copy of map to body transform
            T_map2body = self.get_T_map2body()
            if T_map2body is None:
                return

            # get body position and look direction relative to map
            body_pos_map, body_look_dir_map = self.get_body_position_look_direction(T_map2body)
            
            # get selected landmark data
            selected_landmark_offsets_map, selected_landmark_distances_map = self.get_selected_landmark_offsets_in_map_frame(body_pos_map)

            # run haptic feedback
            self.haptic.process_landmarks(body_look_dir_map, selected_landmark_offsets_map)
            self.haptic_last_update_time = current_time


    def update_audio_feedback(self):
        """
        Update audio feedback
        """

        if not self.feedback_enable or not self.audio.enable_feedback:
            return

        # wait for prior audio to complete if needed
        # (do this so that we have small latency bewteen generating and playing an audio message
        # so that body position content is as accurate as possible when played)
        while self.audio.playing:
            time.sleep(0.01)
        
        current_time = rospy.get_time()

        # limit feedback rate
        if current_time - self.audio_last_update_time < 1.0/self.audio.feedback_update_rate:
            return

        # get local copy of map to body transform
        T_map2body = self.get_T_map2body()
        if T_map2body is None:
            return

        # get body position and look direction relative to map
        body_pos_map, body_look_dir_map = self.get_body_position_look_direction(T_map2body)
        # get body up direction relative to map
        body_up_dir_map = self.get_body_up_direction(T_map2body)
        
        # update audio listener position
        # since this isn't updated by the odometry routine until audio starts playing
        self.audio.update_listener_position(body_pos_map, body_look_dir_map, body_up_dir_map)

        self.update_audio_feedback_local_obstacle_map(current_time)
        self.update_audio_feedback_path(current_time)
        #self.update_audio_feedback_landmarks(T_map2body, current_time)


    def update_audio_feedback_local_obstacle_map(self, current_time: float):
        
        if self.audio.enable_obstacle_alert:
                
            # copy local obstacle map data modified by other threads
            with self.local_obstacles_lock:
                points_map_2d = copy.deepcopy(self.local_obstacles_map_2d)
                grid_width = self.local_obstacles_map_grid_cols
                grid_height = self.local_obstacles_map_grid_rows
                grid_resolution_per_meter = self.local_obstacles_map_grid_resolution_per_meter

            if points_map_2d is None:
                return

            # transform points to horizon-level, body-centered coordinates
            #
            #  Note:  this is not the same as transforming the points completely into the body frame
            #         as the body frame may be pitched or rolled off-level, here we want to
            #         remain level with the ground (level wrt map x,y axes) and only yaw
            #         to align the x-axis with the body heading
            #
            #  Note:  to simplify this partial transformation, first recenter the points at the body
            #         origin and then apply the rotation for change in heading; note that this
            #         is different from the customary transformation procedure of rotate-first,
            #         translate-second
            #
            # get the current body to map transformation
            T_map2body = self.get_T_map2body()
            if T_map2body is None:
                rospy.logwarn("obstacles_local_map_callback(): T_map2body is None, skipping processing")
                return
            # invert to get the map to body transformation
            T_body2map = utility.invertXfm3D(T_map2body)

            # Rotation
            # compute the yaw to rotate from 2D map coordinates to body heading
            roll, pitch, yaw = tf.transformations.euler_from_matrix(T_body2map, 'rxyz')
            zaxis = (0, 0, 1)
            Rz_body_map = tf.transformations.rotation_matrix(yaw, zaxis)[:2,:2]   # extract the 2d rotation component
            # row vector format:
            # take rotation transpose for use with row-vector format
            Rz_map_body = np.transpose(Rz_body_map) 
            #rospy.logwarn(f"Core: Yaw correction (deg): {yaw*180.0/3.14}")

            # Translation
            # get the location of the body origin in map coordinates
            bodyOrigin_map_2d = T_map2body[:2,3]    # becomes a 1D row vector

            # Send to Audio feedback
            #print("process local obstacle map")
            self.audio.process_local_obstacle_map(points_map_2d, bodyOrigin_map_2d, Rz_map_body, 
                                                  grid_width, grid_height, grid_resolution_per_meter,
                                                  self.publish_obstacle_map)
            self.audio_last_update_time = current_time

            # # column vector format:
            # # get the location of the body origin in map coordinates
            # bodyOrigin_map_2d = T_map2body[:2,3].reshape((-1,1))  # reshape to column vector (i.e. 2D array with 1 column)
            # # first recenter on the body origin
            # # then yaw to body heading keeping level with the horizon (i.e., no pitch/roll)
            # points_body_2d = np.matmul(Rz_body_map, (points_map_2d - bodyOrigin_map_2d))
            # # Send local obstacle data to Audio node
            # self.audio.process_local_obstacle_map(points_map_2d, points_body_2d, bodyOrigin_map_2d, Rz_body_map)


    def update_audio_feedback_path(self, current_time):

        if self.is_navigating and self.audio.enable_path_guidance:

            # get current path to destination
            path_plan, path_plan_last_update_time = self.get_path_for_feedback()
            if path_plan is None:
                return

            # check that path was recently updated
            if current_time - path_plan_last_update_time > self.path_plan_max_update_interval:
                # this condition is not an error as it will regularly occur if path goal is not set
                # but we should not keep sending path guidance in this case
                rospy.logdebug(f"CoreNode: last path update occurred {current_time - path_plan_last_update_time} seconds ago, skipping path-based user feedback since path was not recently updated")
                return

            # Send to Audio feedback
            self.audio.process_path(path_plan)
            self.audio_last_update_time = current_time

            # goal_reached = self.check_goal_reached(thresh=0.6) 
            # if goal_reached:
            #     goal_satus_msg = GoalStatus(target_id=self.current_goal.target_id, status=GoalStatus.COMPLETE)
            #     self.pub_goal_status.publish(goal_satus_msg)
            #     self.path_plan = None
            #     if self.nav_goal_idx == len(self.nav_goals) - 1:
            #         self.haptic.play_goal_pattern()
            #         self.audio.play_goal_audio()
            #     self.nav_goal_idx += 1
            #     self.publish_nav_goals_visualization()
            #     return


    # def update_audio_feedback_landmarks(self, T_map2body, current_time):
    #     """
    #     Process audio feedback for landmark localization
    #     """
    #     # audio
    #     landmarks = self.get_landmarks()
    #     if self.audio.enable_feedback:
    #         if len(landmark_map_locations) > 0:
    #             # limit update rate to the audio update period
    #             if current_time - self.audio_last_update_time > 1.0/self.audio.feedback_update_rate:
    #                 self.audio_last_update_time = current_time      
    #                 self.audio.process_landmarks(body_pos_map, body_look_dir_map, landmarks)


    ### GUI Routines 

    def gui_settings_request_callback(self, req: GUISettingsRequest):
        """
        Handle ROS service to apply new settings from GUI
        """

        #rospy.logwarn(f"\n\n==============\nGUI Settings Request\n{req}")

        if req.request_settings:
            # just return current settings
            quick_resp = self.build_gui_settings_response()
            return quick_resp
        
        else:
            # otherwise update core settings to match the message

            # app settings
            if self.feedback_enable != req.feedback_enable:
                self.feedback_enable = req.feedback_enable
                if self.feedback_enable:
                    self.initialize_nav_stats() # begin navigation recording if currently navigating
            self.publish_debug_images = req.debug_images_enable

            # vision settings
            self.vision.setEnableFeedback(req.vision_enable)
            #self.vision.enable_vision_override = req.vision_override
            if req.vision_mode == "None":
                self.vision.mode = VisionMode.NONE
            elif req.vision_mode == "OnlyOverlays":
                self.vision.mode = VisionMode.ONLY_OVERLAYS
            elif req.vision_mode == "Passthrough":
                self.vision.mode = VisionMode.PASSTHROUGH
            elif req.vision_mode == "Depth":
                self.vision.mode = VisionMode.DEPTH      
            elif req.vision_mode == "Argus":
                self.vision.mode = VisionMode.ARGUS
            elif req.vision_mode == "Obstacle":
                self.vision.mode = VisionMode.MAP_OBSTACLE
            else:
                rospy.logerr("Invalid vision_mode, mode not changed!")
            self.vision.foreground_min_intensity = req.vision_foreground_min_intensity
            self.vision.foreground_max_intensity = req.vision_foreground_max_intensity
            self.vision.background_intensity = req.vision_background_intensity
            self.vision.min_depth = req.vision_min_depth
            self.vision.max_depth = req.vision_max_depth
            self.vision.remove_ground_plane = req.vision_remove_ground
            
            # stimulation parameters
            self.stimROI.set_stimulation_parameters(
                width=req.vision_width,
                height=req.vision_height,
                fov_width=req.vision_fov_width,
                fov_height=req.vision_fov_height,
                rotation_deg=req.vision_rotation,
                argus_offset_x=req.argus_offset_x,
                argus_offset_y=req.argus_offset_y
            )
            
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
            self.audio.enable_obstacle_alert = req.audio_enable_obstacle_alert
            self.audio.announce_far_obstacles = req.audio_enable_far_obstacle_alert
            self.audio.enable_path_guidance = req.audio_enable_path_guidance
            self.audio.feedback_update_rate = req.audio_update_rate

            # audio obstacle settings
            self.audio.obstacle_announce_only_closest = req.audio_obstacle_announce_only_closest
            self.audio.obstacle_limit_closest_to_announcement_range = req.audio_obstacle_limit_closest_to_announcement_range
            self.audio.obstacle_announce_range_from_center_near_deg = req.audio_obstacle_announce_angle_from_center_near_deg
            self.audio.obstacle_announce_range_from_center_far_deg = req.audio_obstacle_announce_angle_from_center_far_deg
            self.audio.obstacle_announce_distance_near_ft = req.audio_obstacle_announce_distance_near_ft
            self.audio.obstacle_announce_distance_far_ft = req.audio_obstacle_announce_distance_far_ft
            self.audio.obstacle_clear_distance_near_ft = req.audio_obstacle_clear_distance_near_ft
            self.audio.obstacle_clear_distance_far_ft = req.audio_obstacle_clear_distance_far_ft
            self.audio.obstacle_clearance_angle_deg = req.audio_obstacle_clearance_angle_deg
            self.audio.obstacle_clearance_distance_near_ft = req.audio_obstacle_clearance_distance_near_ft
            self.audio.obstacle_clearance_distance_far_ft = req.audio_obstacle_clearance_distance_far_ft

            # landmark control
            self.vision.show_landmark_mode = req.landmark_visibility
            self.vision.show_occluded_landmarks = req.show_occluded_landmarks
            self.vision.limit_landmark_visibility_depth = req.limit_landmark_visibility_depth
            self.vision.landmark_max_depth_ft = req.landmark_max_depth_ft
            self.vision.landmark_shape = req.landmark_shape
            self.vision.landmark_size = req.landmark_size
            self.vision.landmark_scaling = req.landmark_scaling
            self.vision.landmark_blink_enable = req.landmark_blink_enable
            self.vision.landmark_blink_rate = req.landmark_blink_rate
            self.vision.landmark_shape_elevation_clipping = req.landmark_shape_elevation_clipping

            # goal control
            self.vision.show_goal_mode = req.goal_visibility
            self.vision.show_occluded_goals = req.show_occluded_goals
            self.vision.limit_goal_visibility_depth = req.limit_goal_visibility_depth
            self.vision.goal_max_depth_ft = req.goal_max_depth_ft
            self.vision.goal_shape = req.goal_shape        
            self.vision.goal_size = req.goal_size
            self.vision.goal_scaling = req.goal_scaling
            self.vision.goal_blink_enable = req.goal_blink_enable
            self.vision.goal_blink_rate = req.goal_blink_rate
            self.vision.goal_shape_elevation_clipping = req.goal_shape_elevation_clipping
            # goal type
            if self.goal_type != req.goal_type:
                self.goal_type = req.goal_type
                self.update_nav_goal()
            else:
                self.goal_type = req.goal_type
            self.goal_straight_path_override = req.goal_straight_path_override

            # visual cueing
            self.vision.goal_cueing_outside_fov = req.goal_cueing_outside_fov
            self.vision.landmark_cueing_outside_fov = req.landmark_cueing_outside_fov
            self.vision.visual_cueing_size = req.visual_cueing_size
            self.vision.visual_cueing_blink_rate = req.visual_cueing_blink_rate
            self.vision.goal_reached_cueing = req.visual_goal_reached_cueing

            # mapping control
            self.update_map_always_update(req.map_always_update)

            # nav control
            self.update_nav_goal()
            if req.is_navigating and not self.is_navigating:
                self.start_navigation()
            elif not req.is_navigating and self.is_navigating:
                self.stop_navigation()

            # close map
            if req.is_map_closed and not self.is_map_closed:
                # should only be called once
                self.close_rtabmap()

            # VR control
            vr_settings_changed = self.vr.set_vr_parameters(
                width=req.vision_width,
                height=req.vision_height,
                fov_width=req.vision_fov_width,
                fov_height=req.vision_fov_height,
                rotation=req.vision_rotation,
                display_depth=req.vr_display_depth,
                blur_kernel_size=req.vr_blur_kernel_size,
                blur_interpolation=req.vr_blur_interpolation,
                blur_downsample=req.vr_blur_downsample,
                blur_iterations=req.vr_blur_iterations,
                blur_gamma_correction=req.vr_blur_gamma_correction
            )
            if vr_settings_changed:
                #rospy.logwarn("Publish VRSettings")
                self.pub_vr_settings.publish(self.vr.get_vr_settings_msg())

            # Argus Filter
            self.vision.setArgusFilterParameters(
                req.argus_filter_dog_weight_center,
                req.argus_filter_dog_weight_surround,
                req.argus_filter_ce_contrast_gain,
                req.argus_filter_ce_invariant_pixel_count
            )

            # Rosbag Recording
            if req.is_rosbag_recording == True and self.rosbagRecorder.is_rosbag_recording() == False:
                rospy.loginfo(f"-----> ROSBAG RECORDING START REQUESTED:  (prefix {req.rosbag_output_file_prefix})")
                self.rosbagRecorder.start(req.rosbag_output_file_prefix, req.rosbag_config_file)
            elif req.is_rosbag_recording == False and self.rosbagRecorder.is_rosbag_recording() == True:
                rospy.loginfo("-----> ROSBAG RECORDING STOP REQUESTED:")
                self.rosbagRecorder.stop()

            return self.build_gui_settings_response()


    def build_gui_settings_response(self):
        """
        Build response message to ROS service callback to modify dynamic application settings;
        Returns the current application settings
        """
        resp = GUISettingsResponse()

        # app settings
        resp.feedback_enable = self.feedback_enable

        # gui preset default config directory
        resp.default_gui_preset_file_dir = self.default_gui_preset_file_dir

        # goal control
        resp.goal_visibility = self.vision.show_goal_mode
        resp.show_occluded_goals = self.vision.show_occluded_goals
        resp.limit_goal_visibility_depth = self.vision.limit_goal_visibility_depth
        resp.goal_max_depth_ft = self.vision.goal_max_depth_ft
        resp.goal_type = self.goal_type
        resp.goal_shape = self.vision.goal_shape
        resp.goal_size = self.vision.goal_size
        resp.goal_scaling = self.vision.goal_scaling
        resp.goal_blink_enable = self.vision.goal_blink_enable
        resp.goal_blink_rate = self.vision.goal_blink_rate
        resp.goal_shape_elevation_clipping = self.vision.goal_shape_elevation_clipping
        resp.goal_straight_path_override = self.goal_straight_path_override

        # visual cueing
        resp.goal_cueing_outside_fov = self.vision.goal_cueing_outside_fov
        resp.landmark_cueing_outside_fov = self.vision.landmark_cueing_outside_fov
        resp.visual_cueing_size = self.vision.visual_cueing_size
        resp.visual_cueing_blink_rate = self.vision.visual_cueing_blink_rate
        resp.visual_goal_reached_cueing = self.vision.goal_reached_cueing

        # landmark control
        resp.landmark_visibility = self.vision.show_landmark_mode
        resp.show_occluded_landmarks = self.vision.show_occluded_landmarks
        resp.limit_landmark_visibility_depth = self.vision.limit_landmark_visibility_depth
        resp.landmark_max_depth_ft = self.vision.landmark_max_depth_ft
        resp.landmark_shape = self.vision.landmark_shape
        resp.landmark_size = self.vision.landmark_size
        resp.landmark_scaling = self.vision.landmark_scaling
        resp.landmark_blink_enable = self.vision.landmark_blink_enable
        resp.landmark_blink_rate = self.vision.landmark_blink_rate
        resp.landmark_shape_elevation_clipping = self.vision.landmark_shape_elevation_clipping
        resp.default_landmark_load_dir = self.default_landmark_load_dir
        resp.default_waypoint_load_dir = self.default_waypoint_load_dir
        
        # vision settings
        #resp.vision_override = self.vision.enable_vision_override
        resp.vision_enable = self.vision.enable_feedback
        if self.vision.mode is VisionMode.NONE:
            resp.vision_mode = "None"
        elif self.vision.mode is VisionMode.ONLY_OVERLAYS:
            resp.vision_mode = "OnlyOverlays"
        elif self.vision.mode is VisionMode.PASSTHROUGH:
            resp.vision_mode = "Passthrough"
        elif self.vision.mode is VisionMode.DEPTH:
            resp.vision_mode = "Depth"
        elif self.vision.mode is VisionMode.ARGUS:
            resp.vision_mode = "Argus"
        elif self.vision.mode is VisionMode.MAP_OBSTACLE:
            resp.vision_mode = "Obstacle"
        else: 
            rospy.logerr(f"Invalid vision mode {self.vision.mode}, terminating program")
            assert(False)
        resp.vision_foreground_min_intensity = self.vision.foreground_min_intensity
        resp.vision_foreground_max_intensity = self.vision.foreground_max_intensity
        resp.vision_background_intensity = self.vision.background_intensity
        resp.vision_min_depth = self.vision.min_depth
        resp.vision_max_depth = self.vision.max_depth
        resp.vision_remove_ground = self.vision.remove_ground_plane

        # stimulation parameters
        resp.vision_width = self.stimROI.stim_width 
        resp.vision_height = self.stimROI.stim_height
        resp.vision_fov_width = self.stimROI.stim_fov_w_deg
        resp.vision_fov_height = self.stimROI.stim_fov_h_deg
        resp.vision_rotation = self.stimROI.stim_rotation_deg
        resp.argus_offset_x = self.stimROI.argus_offset_x
        resp.argus_offset_y = self.stimROI.argus_offset_y

        # VR parameters
        resp.vr_display_depth = self.vr.display_depth
        resp.vr_blur_kernel_size = self.vr.blur_kernel_size
        resp.vr_blur_interpolation = self.vr.blur_interpolation
        resp.vr_blur_downsample = self.vr.blur_downsample
        resp.vr_blur_iterations = self.vr.blur_iterations
        resp.vr_blur_gamma_correction = self.vr.blur_gamma_correction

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
        resp.audio_enable_obstacle_alert = self.audio.enable_obstacle_alert
        resp.audio_enable_far_obstacle_alert = self.audio.announce_far_obstacles
        resp.audio_enable_path_guidance = self.audio.enable_path_guidance
        resp.audio_update_rate = self.audio.feedback_update_rate

        # audio obstacle settings
        resp.audio_obstacle_announce_only_closest = self.audio.obstacle_announce_only_closest
        resp.audio_obstacle_limit_closest_to_announcement_range = self.audio.obstacle_limit_closest_to_announcement_range
        resp.audio_obstacle_announce_angle_from_center_near_deg = self.audio.obstacle_announce_range_from_center_near_deg
        resp.audio_obstacle_announce_angle_from_center_far_deg = self.audio.obstacle_announce_range_from_center_far_deg
        resp.audio_obstacle_announce_distance_near_ft = self.audio.obstacle_announce_distance_near_ft
        resp.audio_obstacle_announce_distance_far_ft = self.audio.obstacle_announce_distance_far_ft
        resp.audio_obstacle_clear_distance_near_ft = self.audio.obstacle_clear_distance_near_ft
        resp.audio_obstacle_clear_distance_far_ft = self.audio.obstacle_clear_distance_far_ft
        resp.audio_obstacle_clearance_angle_deg = self.audio.obstacle_clearance_angle_deg
        resp.audio_obstacle_clearance_distance_near_ft = self.audio.obstacle_clearance_distance_near_ft
        resp.audio_obstacle_clearance_distance_far_ft = self.audio.obstacle_clearance_distance_far_ft

        # mapping control
        resp.map_always_update = self.map_always_update
        resp.is_navigating = self.is_navigating
        resp.is_map_closed = self.is_map_closed

        # Argus Filter
        resp.argus_filter_dog_weight_center, \
        resp.argus_filter_dog_weight_surround, \
        resp.argus_filter_ce_contrast_gain, \
        resp.argus_filter_ce_invariant_pixel_count = self.vision.getArgusFilterParameters()

        # rosbag recording
        resp.is_rosbag_recording = self.rosbagRecorder.is_rosbag_recording()
        # rosbag output file
        resp.rosbag_output_file_prefix = self.rosbagRecorder.rosbag_output_file_prefix
        # rosbag config file
        resp.rosbag_config_file = self.rosbagRecorder.rosbag_config_file
        # rosbag default config directory
        resp.default_rosbag_config_dir = self.rosbagRecorder.default_rosbag_config_dir

        return resp


    ### ROS Callbacks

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
        # create global copies of the mapping data for this odom callback
        # so that we don't need to lock and copy the mapping data at every
        # odom callback, but only when the mapping changed
        if self.mapping_updated_for_odom:

            with self.mapping_lock:
                self.T_map2body_mapping_for_odom = np.copy(self.T_map2body_mapping)
                self.mapping_time_for_odom = self.mapping_msg.header.stamp.to_sec()
                self.mapping_updated_for_odom = False

        # find odom message corresponding to the last mapping update
        if self.last_odom_mapping_time < self.mapping_time_for_odom:

            #rospy.logdebug("odom_callback: find odom for mapping update")

            if len(self.odom_queue) == 0:
                rospy.logdebug(f"no odom msg in queue for mapping update time {self.mapping_time_for_odom}")
                return

            # find odom message corresponding to the last mapping update
            q_item = None
            while len(self.odom_queue) > 0:
                q_time, q_pose = self.odom_queue.pop()
                if q_time >= self.mapping_time_for_odom:
                    # add last item back to front of queue in case odom gets ahead of mapping
                    # we don't want to loop on the odom callback and continue removing messages
                    self.odom_queue.append((q_time, q_pose))
                    break
            if q_time < self.mapping_time_for_odom or abs(q_time - self.mapping_time_for_odom) > self.max_odom_mapping_time_difference:
                # no odom match found
                # this can happen if an odom message is available but still in the ros queue
                # if this callback isn't being called frequent enough; so return without warning
                # to engage the callback again and read the next message held in queue
                #rospy.logwarn(f"no odom msg matches mapping update time {self.mapping_time_for_odom}, closest odom time {q_time}, difference {q_time - self.mapping_time_for_odom} seconds")
                return
            #rospy.logdebug(f"found odom msg {q_time} matching mapping update time {self.mapping_time_for_odom}")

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
            self.T_body2odom_last_mapping_update = tf.transformations.inverse_matrix(self.T_odom2body_last_mapping_update)

            # rospy.logwarn(f"=========  odom mapping update  (time: {q_time})")
            # rospy.logwarn(f"T_map2body:          {self.T_map2body[:3,3]}  {tf.transformations.quaternion_from_matrix(self.T_map2body)}")
            # rospy.logwarn(f"T_map2body_mapping:  {self.T_map2body_mapping[:3,3]}  {tf.transformations.quaternion_from_matrix(self.T_map2body_mapping)}")
            # rospy.logwarn(f"T_odom2body_last_mapping_update: {self.T_odom2body_last_mapping_update[:3,3]}  {tf.transformations.quaternion_from_matrix(self.T_odom2body_last_mapping_update)}")

            self.last_odom_mapping_time = self.mapping_time_for_odom

        # apply incremental pose change from odometry to update the map pose estimate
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
        with self.T_map2body_lock:
            T_delta = np.matmul(T_odom2body, self.T_body2odom_last_mapping_update)
            self.T_map2body = np.matmul(T_delta, self.T_map2body_mapping_for_odom)

        with self.Tmap2body_queue_rgbd_lock:
            self.Tmap2body_queue_rgbd.append((msg.header.stamp.to_sec(), self.T_map2body))

        # path logging
        if self.is_nav_recording:
            current_time = rospy.get_time()
            T_map2body = self.get_T_map2body()

            if self.traversed_path_last_update_time is None or \
                    current_time - self.traversed_path_last_update_time >= self.traversed_path_update_interval:

                # append current pose to path log
                current_pose = PoseStamped()
                current_pose.header.stamp = rospy.Time.from_sec(current_time)
                current_pose.header.frame_id = "world"
                current_pose.header.seq = len(self.traversed_path.poses) + 1
                current_pose.pose = utility.T_to_PoseMsg(T_map2body)

                with self.traversed_path_lock:
                    self.traversed_path.poses.append(current_pose)
                    self.traversed_path_last_update_time = current_time

        
        # update audio listener position if audio is playing
        if self.audio.enable_feedback and self.audio.playing:
            T_map2body = self.get_T_map2body()
            
            # get body position and look direction relative to map
            body_pos_map, body_look_dir_map = self.get_body_position_look_direction(T_map2body)
            # get body up direction relative to map
            body_up_dir_map = self.get_body_up_direction(T_map2body)
            
            # update listener position for audio
            self.audio.update_listener_position(body_pos_map, body_look_dir_map, body_up_dir_map)


        # # propogate the new pose to user feedback at the auxiliary feedback update rate
        # odom_time = msg.header.stamp.to_sec()
        # if odom_time - self.last_odom_update_time >= 1.0/self.odom_update_rate:

        #     #rospy.logdebug("odom_callback: update map pose")
        #     self.last_odom_update_time = odom_time

        #     # rospy.logwarn(f"=========  odom update  (time: {odom_time})")
        #     # rospy.logwarn(f"T_odom2body:         {T_odom2body[:3,3]}  {tf.transformations.quaternion_from_matrix(T_odom2body)}")
        #     # rospy.logwarn(f"T_odom2body_last_mapping_update: {self.T_odom2body_last_mapping_update[:3,3]}  {tf.transformations.quaternion_from_matrix(self.T_odom2body_last_mapping_update)}")
        #     # rospy.logwarn(f"T_delta:             {T_delta[:3,3]}  {tf.transformations.quaternion_from_matrix(T_delta)}")
        #     # rospy.logwarn(f"T_map2body:          {self.T_map2body[:3,3]}  {tf.transformations.quaternion_from_matrix(self.T_map2body)}")
        #     # rospy.logwarn(f"T_map2body_mapping:  {self.T_map2body_mapping[:3,3]}  {tf.transformations.quaternion_from_matrix(self.T_map2body_mapping)}")

        #     # update user feedback
        #     self.update_haptic_feedback()


    def rgbds_callback(self, msg: RGBDSemanticDetection):
        """
        Callback for RGB Depth Semantic images
        """

        #rospy.logdebug("rgbds_callback()")

        if self.feedback_enable:

            # transforms
            # get static camera to body transformation
            T_body2cam = self.get_T_body2cam()
            # get time-synchronized camera pose for this data
            rgbd_time = msg.header.stamp.to_sec()
            T_map2body = None
            with self.Tmap2body_queue_rgbd_lock:
                while self.Tmap2body_queue_rgbd and self.Tmap2body_queue_rgbd[0][0] < rgbd_time + self.rgbd_odom_time_offset:
                    pose_time, T_map2body = self.Tmap2body_queue_rgbd.popleft()
            # compute camera to map transformation
            T_map2cam = None
            if T_body2cam is not None and T_map2body is not None:
                T_map2cam = np.matmul(T_map2body, T_body2cam)

            # ground / ceiling height
            with self.gnd_height_lock:
                gnd_height = self.gnd_reference_height

            image_precropped = False

            # Mode: ARGUS
            if self.vision.mode is VisionMode.ARGUS:
                # get image
                rgbImg = self.cv_bridge.imgmsg_to_cv2(msg.rgb, desired_encoding="passthrough")
                # run Argus pipeline
                procImg = self.vision.process_argus_filter(rgbImg)
                image_precropped = True

            # Mode: DEPTH
            elif self.vision.mode is VisionMode.DEPTH:
                # get image
                depthImg = self.cv_bridge.imgmsg_to_cv2(msg.depth, desired_encoding="passthrough")
                # run image pipeline
                procImg = self.vision.process_depth_filter(depthImg, gnd_height, gnd_height+2.0, T_map2cam) #, debug_publisher)

            # Mode: PASSTHROUGH
            elif self.vision.mode is VisionMode.PASSTHROUGH:
                # get image
                rgbImg = self.cv_bridge.imgmsg_to_cv2(msg.rgb, desired_encoding="passthrough")
                # run image pipeline
                procImg = self.vision.process_passthrough(rgbImg)

            # Mode: ONLY_OVERLAYS
            elif self.vision.mode is VisionMode.ONLY_OVERLAYS:
                # get image
                rgbImg = self.cv_bridge.imgmsg_to_cv2(msg.rgb, desired_encoding="passthrough")
                # run image pipeline
                procImg = self.vision.process_only_overlays(rgbImg)

            # Mode: NONE
            elif self.vision.mode is VisionMode.NONE:
                # generate blank image with background intensity 
                procImg = np.ones((self.stimROI.stim_height, self.stimROI.stim_width), dtype=np.uint8) * self.vision.background_intensity
                image_precropped = True

            else:
                rospy.logerr(f"Invalid Vision Mode {self.vision.mode}")
                return

            #
            # NOTE: MAP_OBSTACLE mode is handled in obstacle_frame_data_callback
            #
            # # Mode: OBSTACLE
            # elif self.vision.mode is VisionMode.OBSTACLE:
            #     # # get images
            #     # depthImg = self.cv_bridge.imgmsg_to_cv2(msg.depth, desired_encoding="passthrough")
            #     # semanticImg = self.cv_bridge.imgmsg_to_cv2(msg.semantic_mask, desired_encoding="passthrough")
            #     # # run image pipeline
            #     # self.vision.process_obstacle_filter(depthImg, semanticImg)

            if not image_precropped:

                # process vision overlays on the full-res image
                # (image modified in-place)
                if T_map2cam is not None:
                    self.processVisionOverlays(procImg, T_map2cam, gnd_height)

                # now crop to ROI
                roiImg = self.stimROI.crop_to_roi(procImg, interp=cv2.INTER_NEAREST)

                # downsample to implant resolution
                stimImg = cv2.resize(roiImg, (self.stimROI.stim_width, self.stimROI.stim_height), cv2.INTER_NEAREST)
                
                # debug publishing
                if self.publish_debug_images:
                    # publish full-res processed image as debug
                    debugImg = self.stimROI.draw_roi_on_image(procImg)
                    debugImg = np.stack((debugImg,)*3, axis=-1)  # convert to rgb
                    self.publish_debug_img_1(debugImg)
            else:
                stimImg = procImg

            if T_map2cam is not None:
                # process vision cueing on the final stimulation image
                #
                #   NOTE: presently, this is only works properly for a non-rotated ROI
                #
                self.processVisionCueingOverlaysOnROI(stimImg, T_map2cam)

        else:
            # user feedback disabled, send a blank image to clear the visual display
            stimImg = np.zeros((self.stimROI.stim_height, self.stimROI.stim_width), dtype=np.uint8)

        # send vision feedback
        self.vision.sendVisionFeedback(stimImg, rospy.Time.now())


    def path_callback(self, msg):
        """
        Updates path from path planner
        """
        # No in use --------------
        # # Get TF tranform from base_link to world coordinates
        # try:
        #     (trans,rot) = self.listener.lookupTransform('/device_base/base_link', '/world', rospy.Time(0))
        # except (tf.LookupException, tf.ConnectivityException, tf.ExtrapolationException):
        #     rospy.logerr("CoreNode: TF lookup failed")
        #     return
        #  --------------

        # extract path from message
        # a path msg from nav control will always have at least 2 poses:
        #   [0] - your current position
        #   [1] - the first offset point along the computed trajectory
        #
        # a path msg with only 1 pose is used to clear to the path
        # trajectory on rviz and should not be processed for user feedback
        if len(msg.poses) <= 1:
            path_plan = None
        else:   
            path_plan = np.zeros((3, len(msg.poses)))
            for (i, pose_stamped) in enumerate(msg.poses):
                path_plan[0, i] = pose_stamped.pose.position.x
                path_plan[1, i] = pose_stamped.pose.position.y

        with self.path_plan_lock:
            self.path_plan = path_plan
            self.path_plan_last_update_time = rospy.get_time()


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


        with self.mapping_lock:
            self.T_map2body_mapping = utility.buildXfm3D(R_map2body_mapping[:3,:3], t_map2body_mapping)
            self.mapping_msg = msg
            self.mapping_updated_for_odom = True

        # rospy.logwarn(f"=========  mapping update  (time: {mapping_time})")
        # rospy.logwarn(f"T_map2body_mapping:  {self.T_map2body_mapping[:3,3]}  {tf.transformations.quaternion_from_matrix(self.T_map2body_mapping)}")
        # #rospy.logwarn(f"T_map2body:          {self.T_map2body[:3,3]}  {tf.transformations.quaternion_from_matrix(self.T_map2body)}")        

        # Landmarks
        if time.time() - self.landmark_update_time > self.landmark_update_period:                        
            # update landmark postions and selected landmark
            self.update_landmark_map_locations()
            self.landmark_update_time = time.time()


    def ground_height_callback(self, msg):
        """
        ROS callback updating the ground reference height
        """
        with self.gnd_height_lock:
            self.gnd_reference_height = msg.octomap_gnd_height

    def tactor_index_functions_request_callback(self, req: TactorIndexFunctions):
        """
        ROS service callback to handle request for haptic tactor index functions
        (typically called by GUI)
        """
        resp = TactorIndexFunctionsResponse()
        
        resp.indexed_tactor_functions = self.app_cfg['haptic']['indexed_tactor_functions']
        return resp


    def set_goal_coordinate_callback(self, msg: Point):

        with self.gui_goal_coordinate_lock:
            self.gui_goal_coordinate = msg

        if self.goal_type == "Coordinate":
            self.update_nav_goal()


    def set_selected_landmark_callback(self, msg: Int32):

        with self.landmarks_lock:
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
        self.update_waypoints_with_landmark_positions(waypoints)
        
        with self.waypoints_lock:
            self.waypoints = waypoints
            self.current_waypoint_index = msg.current_waypoint_index
        
        # update visualizations
        self.publish_gui_waypoints()
        self.publish_nav_goals_visualization()

        if self.goal_type == "Waypoint":
            self.update_nav_goal()


    def add_landmark_to_waypoints_callback(self, msg: Int32):

        with self.waypoints_lock:
            # add the specified landmark id to waypoints
            landmark_id = msg.data
            landmark = self.get_landmark_by_id(landmark_id)
            if landmark is None:
                rospy.logerr(f"Landmark ID {landmark_id} not found; could not add landmark to waypoints")
                return
            else:
                wpt = Waypoint()
                wpt.position = Point(
                    landmark.landmarkPose_WorldCoords.translation.x, 
                    landmark.landmarkPose_WorldCoords.translation.y, 
                    landmark.landmarkPose_WorldCoords.translation.z
                )
                wpt.name = landmark.description
                self.waypoints.append(wpt)

        self.publish_gui_waypoints()

        if self.goal_type == "Waypoint":
            self.update_nav_goal()        


    def rviz_waypoints_callback(self, msg: Waypoints):
        """
        Set waypoints from RVIZ as the new nav goals
        """

        waypoints = msg.waypoints
        self.update_waypoints_with_landmark_positions(waypoints)

        with self.waypoints_lock:
            self.waypoints = waypoints
            
        # publish updates
        self.publish_gui_waypoints()

        if self.goal_type == "Waypoint":
            self.update_nav_goal()


    # def tracked_visibility_pts_callback(self, msg: TrackedVisibilityPts):
    #     """
    #     Update the visibility status of visible-point tracking
    #     """
    #     pass


    def obstacles_local_map_callback(self, msg: ObstaclesLocalMap):     

        # load the map points into a numpy array (x,y components only)
        # row vector format:
        points_map_2d = np.empty((len(msg.point_cloud.points),2))
        for i, point in enumerate(msg.point_cloud.points):
            points_map_2d[i,0] = point.x
            points_map_2d[i,1] = point.y
            #points_map_2d[i,:] = np.array([point.x, point.y])
        # # column vector format:
        # points_map_2d = np.empty((2,len(msg.point_cloud.points)))
        # for i, point in enumerate(msg.point_cloud.points):
        #     points_map_2d[:,i] = np.array([point.x, point.y])

        with self.local_obstacles_lock:
            self.local_obstacles_map_2d = points_map_2d
            self.local_obstacles_map_grid_cols = msg.grid_cols
            self.local_obstacles_map_grid_rows = msg.grid_rows
            self.local_obstacles_map_grid_resolution_per_meter = msg.grid_resolution_per_meter


    def remove_all_landmarks_from_map_callback(self, msg: EmptyMsg):

        # wait for service to come online (wait indefinitely)
        service_online = False
        timeout_period = 3.0
        while not service_online:
            try:
                rospy.wait_for_service(self.srv_landmarks_remove_topic, timeout_period)
                service_online = True
            except rospy.ROSException as e:
                rospy.logerr(f"Timeout waiting for service '{self.srv_landmarks_remove_topic}'")
                timeout_period = 10.0

        # send service request
        reqMsg = LandmarksRemoveRequest()
        reqMsg.removeAll = True
        try:
            response = self.proxy_landmarks_remove(reqMsg)
        except rospy.ServiceException as e:
            rospy.logerr("Service call failed: %s"%e)


    def set_landmarks_size_callback(self, msg: Landmarks):

        with self.landmarks_lock:
            for msg_landmark in msg.landmarks:
                for landmark in self.landmarks:
                    if landmark.landmarkId == msg_landmark.landmarkId:
                        # update landmark size
                        landmark.landmarkSize = msg_landmark.landmarkSize


    def show_obstacle_map_callback(self, msg: Bool):
        self.publish_obstacle_map = msg.data


    def ugv_goal_status_callback(self, msg: GoalStatus):

        #rospy.logwarn(f"CoreNode::ugv_goal_status_callback...\n{msg}")

        if msg.status == msg.COMPLETE or \
           msg.status == msg.MOVED_GOAL_COMPLETE:
            
            #rospy.logdebug(f"UGV Goal Status Callback: COMPLETE or MOVED_GOAL_COMPLETE")

            with self.nav_goals_lock:
                if self.nav_goal_idx == len(self.nav_goals) - 1:
                    final_goal_reached = True
                else:
                    final_goal_reached = False

            if final_goal_reached:
                #rospy.logdebug(f"   ...final goal reached")
                self.final_goal_reached()

            else:
                if self.goal_type == "Waypoint":
                    #rospy.logdebug(f"   ...moving to next waypoint")
                    # select next goal
                    with self.waypoints_lock:
                        self.current_waypoint_index += 1
                    self.publish_gui_waypoints()
                    self.update_nav_goal()
                else:
                    rospy.logerr("UGV Goal Status Callback: COMPLETE -- not using waypoints, yet final goal not reached; this should never happen")
                    #assert(False)

        elif msg.status == msg.FAILURE:
            rospy.logerr("UGV Goal Status Callback: FAILURE")
        
        elif msg.status == msg.MOVED_GOAL:
            #rospy.logdebug(f"UGV Goal Status Callback: MOVED_GOAL (pass)")
            pass


    def get_nav_goals_callback(self, req: NavGoalsRequest):
        """ ROS service callback to get the nav goals as messa
        """

        res = NavGoalsResponse()

        with self.nav_goals_lock:
            # goals are in order: first index -> start ... last index -> stop
            nav_goals = copy.deepcopy(self.nav_goals) # deep copy
            nav_goal_idx = self.nav_goal_idx          # current 

        res.waypoints = nav_goals
        res.current_waypoint_index = nav_goal_idx

        if req.save_to_file:
            timestamp = datetime.now().strftime("%H_%M_%S")
            output_dir = self.app_cfg["rosbag_recorder"]["rosbag_output_dir"]
            file_name = f"nav-goals_{timestamp}.yaml"
            output_dir = output_dir.split("/")[0:-1]
            output_dir = os_path.join(*output_dir)
            
            output_file_dir = os_path.join(self.rosbagRecorder.user_home_dir, output_dir, "nav_goals")
            os.makedirs(output_file_dir, exist_ok=True)

            outputfile_path = os_path.join(output_file_dir, file_name)

            data = self.__nav_goals_to_dict(nav_goal_idx, nav_goals)

            with open(outputfile_path, 'w') as stream:
                yaml.dump(data, stream, default_flow_style=False, allow_unicode=True)

        return res


    def set_vision_override_callback(self, msg: SetBoolRequest):

        res = SetBoolResponse()
        res.success = self.vision.setVisionOverrideEnable(msg.data)
        return res


    def gui_load_landmarks_from_file_callback(self, msg: String):

        filename = msg.data
        if not os.path.exists(filename):
            return
        # parse yaml file containing list of landmarks
        yaml_data = None
        with open(filename, 'r') as stream:
            try:
                yaml_data = yaml.safe_load(stream)
            except yaml.YAMLError as exc:
                rospy.logerr(exc)
                return
        # yaml data validation
        if yaml_data is None:
            rospy.logwarn(f"No YAML data loaded from landmark file {filename}")
            return
        if "landmarks_map_coords" not in yaml_data and "landmarks_body_coords" not in yaml_data:
            rospy.logwarn(f"landmark file {filename} does not have landmarks_map_coords or landmarks_body_coords entries; no landmarks added")
            return

        timestamp = rospy.get_time()

        # get needed transforms
        T_cam2body = self.get_T_cam2body()
        T_map2body = self.get_T_map2body()
        T_body2map = tf.transformations.inverse_matrix(T_map2body)
        T_cam2map = np.matmul(T_cam2body, T_body2map)
        T_map2cam = tf.transformations.inverse_matrix(T_cam2map)
        # build odometry transform for camera to map coordinates
        quat = tf.transformations.quaternion_from_matrix(T_map2cam)
        transform_map2cam = Transform()
        transform_map2cam.translation.x = T_map2cam[3,0]
        transform_map2cam.translation.y = T_map2cam[3,1]
        transform_map2cam.translation.z = T_map2cam[3,2]
        transform_map2cam.rotation.x = quat[0]
        transform_map2cam.rotation.y = quat[1]
        transform_map2cam.rotation.z = quat[2]
        transform_map2cam.rotation.w = quat[3]

        # process YAML data
        landmarks = []
        # process map-coordinate landmarks
        if "landmarks_map_coords" in yaml_data and yaml_data["landmarks_map_coords"] is not None:
            for yaml_landmark in yaml_data["landmarks_map_coords"]:
                
                #print(f"yaml_landmark (map_coords)\n {yaml_landmark}")

                landmark = Landmark()
                landmark.landmarkId = yaml_landmark[0]
                landmark.description = yaml_landmark[1]
                landmark.timeStamp = timestamp
                # get the landmark position in camera coordinates
                pos = yaml_landmark[2] # 3-element vector
                pos.append(1) # add 4th-element for homogeneous vector
                P_map = np.array(pos).reshape(4,1)
                P_cam = np.matmul(T_cam2map, P_map)
                # store the landmark pose in camera coordinates
                transform = Transform()
                transform.translation.x = P_cam[0]
                transform.translation.y = P_cam[1]
                transform.translation.z = P_cam[2]
                transform.rotation.w = 1
                landmark.landmarkPose = transform
                # store odometry transform
                landmark.odometryPose = transform_map2cam
                # set a non-zero covariance along the diagonal
                convariance = np.zeros((6, 6), dtype=np.double)
                np.fill_diagonal(convariance, 0.01)
                convarianceArray = np.reshape(convariance, (36))
                landmark.covariance = convarianceArray.tolist()
                # landmark size
                landmark.landmarkSize = yaml_landmark[3]
                landmarks.append(landmark)

        # process body-coordinate landmarks
        if "landmarks_body_coords" in yaml_data and yaml_data["landmarks_body_coords"] is not None:
            for yaml_landmark in yaml_data["landmarks_body_coords"]:
                
                #print(f"yaml_landmark (body_coords)\n {yaml_landmark}")

                landmark = Landmark()
                landmark.landmarkId = yaml_landmark[0]
                landmark.description = yaml_landmark[1]
                landmark.timeStamp = timestamp
                # get the landmark position in camera coordinates
                pos = yaml_landmark[2] # 3-element vector
                pos.append(1) # add 4th-element for homogeneous vector
                P_body = np.array(pos).reshape(4,1)
                P_cam = np.matmul(T_cam2body, P_body)
                # store the landmark pose in camera coordinates
                transform = Transform()
                transform.translation.x = P_cam[0]
                transform.translation.y = P_cam[1]
                transform.translation.z = P_cam[2]
                transform.rotation.w = 1
                landmark.landmarkPose = transform
                # store odometry transform
                landmark.odometryPose = transform_map2cam
                # set a non-zero covariance along the diagonal
                convariance = np.zeros((6, 6), dtype=np.double)
                np.fill_diagonal(convariance, 0.01)
                convarianceArray = np.reshape(convariance, (36))
                landmark.covariance = convarianceArray.tolist()
                # landmark size
                landmark.landmarkSize = yaml_landmark[3]
                landmarks.append(landmark)

        self.add_landmarks_to_map(landmarks)


    def gui_load_waypoints_from_file_callback(self, msg: String):

        filename = msg.data
        if not os.path.exists(filename):
            return
        # parse yaml file containing list of waypoints
        yaml_data = None
        with open(filename, 'r') as stream:
            try:
                yaml_data = yaml.safe_load(stream)
            except yaml.YAMLError as exc:
                rospy.logerr(exc)
                return
        # yaml data validation
        if yaml_data is None:
            rospy.logwarn(f"No YAML data loaded from waypoint file {filename}")
            return
        if "waypoints_map_coords" not in yaml_data:
            rospy.logwarn(f"waypoints file {filename} does not have waypoints_map_coords entry; no waypoints added")
            return

        # process YAML data
        # process map-coordinate waypoints
        if "waypoints_map_coords" in yaml_data and yaml_data["waypoints_map_coords"] is not None:
            with self.waypoints_lock:
                for yaml_waypoint in yaml_data["waypoints_map_coords"]:
                    
                    #print(f"yaml_waypoint (map_coords)\n {yaml_waypoint}")

                    wpt = Waypoint()
                    wpt.name = yaml_waypoint[0]
                    wpt.position = Point(
                        yaml_waypoint[1][0], 
                        yaml_waypoint[1][1], 
                        yaml_waypoint[1][2]
                    )
                    self.waypoints.append(wpt)

            self.publish_gui_waypoints()

            if self.goal_type == "Waypoint":
                self.update_nav_goal()


    def gui_save_waypoints_to_file_callback(self, msg: String):

        # store waypoint data to a dictionary for writing to a yaml file
        wpt_dict = {'waypoints_map_coords': []}
        with self.waypoints_lock:
            for wpt in self.waypoints:
                wpt_dict['waypoints_map_coords'].append([wpt.name, [wpt.position.x, wpt.position.y, wpt.position.z]])

        # write data to yaml file
        filename = msg.data
        with open(filename, 'w') as stream:
            yaml.dump(wpt_dict, stream)

            print(f"\nWrote waypoints to YAML file {filename}:\n{yaml.dump(wpt_dict)}\n\n")


    # ROS Publishing Routines

    def publish_debug_img_1(self, img, stamp=None):
        """
        Publish debug image if any subscribers exist
        """
        if self.pub_debug_img_1.get_num_connections() > 0:
            self.pub_debug_img_1_count += 1
            msg = self.cv_bridge.cv2_to_imgmsg(img, encoding="passthrough")
            msg.header.seq = self.pub_debug_img_1_count
            if stamp:
                msg.header.stamp = stamp
            self.pub_debug_img_1.publish(msg)


    def publish_gui_waypoints(self):
        """
        Publish waypoints to GUI
        """
        msg = Waypoints()
        with self.waypoints_lock:
            msg.waypoints = self.waypoints.copy()   # shallow copy
            msg.current_waypoint_index = self.current_waypoint_index

        self.pub_waypoints_to_gui.publish(msg)


    def publish_gui_goal_coord(self):
        
        msg = Point()

        # publish the active goal
        if self.nav_goal_idx >= 0 and self.nav_goal_idx < len(self.nav_goals):
            with self.nav_goals_lock:
                msg = copy.copy(self.nav_goals[self.nav_goal_idx].position)     # shallow copy

        # publish zero goal point if no active goal
        self.pub_goal_coord_to_gui.publish(msg)


    def publish_rviz_goals(self):

        msg = Waypoints()
        with self.nav_goals_lock:
            msg.waypoints = self.nav_goals.copy()   # shallow copy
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
        with self.nav_goals_lock:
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

                #rospy.logwarn(f"CoreNode::publish_ugv_goal\n{goal}")

                self.pub_ugv_goal.publish(goal)
                #rospy.loginfo(f"publish_ugv_goal\n{goal}")

                with self.last_pub_nav_goal_lock:
                    self.last_pub_nav_goal = self.nav_goals[self.nav_goal_idx]


    def publish_stop_ugv_goal(self):
        """
        Tell UGV controller to stop navigating
        """
        goal = Goal()
        goal.target_id = "-1"
        goal.is2D = True

        #rospy.logwarn(f"CoreNode::publish_stop_ugv_goal\n{goal}")

        self.pub_ugv_goal.publish(goal)

        with self.last_pub_nav_goal_lock:
            self.last_pub_nav_goal = None

        #rospy.loginfo(f"publish_stop_ugv_goal\n{goal}")


    def publish_clear_trajectory(self):
        msg = Path()
        msg.header.frame_id = 'world'
        #pose = PoseStamped()
        #pose.header.frame_id = 'world'
        
        #rospy.logwarn(f"CoreNode::publish_clear_trajectory\n{msg}")
        self.pub_trajectory.publish(msg)


    def publish_set_gui_settings(self):

        msg = self.build_gui_settings_response()
        self.pub_set_gui_settings.publish(msg)


    # Support Routines

    def update_map_always_update(self, setting=None):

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
            resp = update_map_query(SetBoolRequest(setting))
            self.map_always_update = resp.success
        except rospy.ServiceException as e:
            rospy.logerr("rtabmap always update service call failed: %s"%e)
            return


    def getNavOverlayPoint(self):

        nav_pt = None
        # Select nav goal overlay by mode
        if self.vision.show_goal_mode == 'None':
            nav_pt = None
        elif self.vision.show_goal_mode == 'Waypoint':
            nav_pt = self.get_nav_goal_pt()
        elif self.vision.show_goal_mode == 'FinalGoal':
            nav_pt = self.get_final_nav_goal_pt()
        elif self.vision.show_goal_mode == 'Path':
            with self.path_plan_lock:
                path_plan = np.copy(self.path_plan)  # path_plan[0:3,:]
            # show the first knot in the computed path trajectory
            # (path_plan[0] holds the current position therefore we need path_plan[1])
            if path_plan is not None and len(path_plan.shape) == 2:
                if path_plan.shape[0] < 3:
                    nav_pt = None
                else:
                    nav_pt = path_plan[:3, 1]    # first path_plan knot [x,y,z]
        else:
            rospy.logerr(f'invalid show_goal_mode {self.vision.show_goal_mode}')
            nav_pt = None
        return nav_pt
    

    def processVisionOverlays(self, image, T_map2cam, gnd_height):
        """
        This routine processes vision feedback overlays for a full-resolution image

        Params
            procImage    full-resolution processed image prior to crop and downscaling for ROI
        """

        # TODO: check if nav goal / landmarks are visible (not blocked by obstacles)
        # TODO: scale nav goal brightness for some settings (i.e., Depth)?

        T_cam2map = tf.transformations.inverse_matrix(T_map2cam)
        ceil_height = gnd_height + 2

        # ---------------
        # Nav Goal

        nav_pt = self.getNavOverlayPoint()
        if nav_pt is not None:
            # overlay nav goal on image
            self.vision.overlay_nav_goal(image, nav_pt, T_cam2map, gnd_height, ceil_height)

        # ---------------
        # Landmarks

        # get landmark offsets relative to map
        landmarks_map, selected_landmarks_map = self.get_landmarks_in_map_frame()

        # select visible landmarks
        if self.vision.show_landmark_mode == 'None':
            landmarks = []
        elif self.vision.show_landmark_mode == 'Selected':
            landmarks = selected_landmarks_map
        elif self.vision.show_landmark_mode == 'All':
            landmarks = landmarks_map
        else:
            rospy.logerr(f'invalid show_landmark_mode {self.vision.show_landmark_mode}')
            landmarks = []

        # overlay landmark points
        self.vision.overlay_landmarks(image, landmarks, T_cam2map, gnd_height, ceil_height)


    def processVisionCueingOverlaysOnROI(self, stimImg, T_map2cam):
        """
        This routine processes vision feedback overlays for cueing to points outside
        the ROI field of view.

        NOTE: this implementation only works properly for non-rotated ROI

        Params
            stimImg    cropped and downsampled ROI image
        """

        # get the current transformation from body to map coordinates
        T_map2body = self.get_T_map2body()
        if T_map2body is None:
            return

        # get body position and look direction relative to map
        body_pos_map, body_look_dir_map = self.get_body_position_look_direction(T_map2body)

        # ---------------
        # Nav Goal

        if self.vision.show_goal_mode != 'None' and self.vision.goal_cueing_outside_fov:

            # overlay nav point on image
            nav_pt = self.getNavOverlayPoint()
            if nav_pt is not None:
            
                # get nav goal offset relative to map
                goal_offset_map, goal_distance_map = self.get_pt_offset_in_map_frame(nav_pt, body_pos_map)
                
                # process nav goal overlay
                if goal_distance_map is not None and goal_offset_map is not None:
                    self.vision.cue_point_outside_roi_fov(stimImg, body_look_dir_map, goal_offset_map)

        # ---------------
        # Landmarks

        if self.vision.landmark_cueing_outside_fov:

            # get landmark offsets relative to map
            landmark_offsets_map, landmark_distances_map, \
            selected_landmark_offsets_map, selected_landmark_distances_map = self.get_landmark_offsets_in_map_frame(body_pos_map)

            # select what landmarks to display
            if self.vision.show_landmark_mode == 'All':
                landmark_offsets = landmark_offsets_map
            elif self.vision.show_landmark_mode == 'Selected':
                landmark_offsets = selected_landmark_offsets_map
            elif self.vision.show_landmark_mode == 'None':
                landmark_offsets = []
            else: assert(False)

            # process landmark cue overlay
            for landmark_offset in landmark_offsets:
                self.vision.cue_point_outside_roi_fov(stimImg, body_look_dir_map, landmark_offset)

        # ----------
        # final_goal_reached
        if self.vision_final_goal_reached and self.vision.goal_reached_cueing:
            goal_reached_cue_completed = self.vision.overlay_goal_reached_cue_roi(stimImg)
            if goal_reached_cue_completed:
                # update if cueing when cueing comepleted
                self.vision_final_goal_reached = False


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

        except rospy.ServiceException as e:
            rospy.logerr("Service call failed: %s"%e)
            return

        else:
            with self.landmarks_lock:

                # if size for a new landmark is not specified and if the landmark
                # already exists, then transfer the old landmark size to the new
                # landmark in case the size of this landmark was set by the GUI
                for new_landmark in resp1.landmarks:
                    # don't transfer old landmark size if new landmark size is specified
                    if new_landmark.landmarkSize != 0:
                        continue
                    # transfer landmark size from old landmark if same landmark is found
                    for landmark in self.landmarks:
                        if new_landmark.landmarkId == landmark.landmarkId:
                            new_landmark.landmarkSize = landmark.landmarkSize

                # update global landmark variables
                self.landmarks = resp1.landmarks

                # update gui landmarks
                landmarks = self.landmarks.copy()
                
            msg = Landmarks()
            msg.landmarks = landmarks
            self.pub_landmarks_to_gui.publish(msg)

        # update landmark-based positions stored elsewhere
        self.update_nav_goals_and_waypoints_with_landmark_positions()


    def add_landmarks_to_map(self, landmarks: Landmarks):

        # wait for service to come online (wait indefinitely)
        service_online = False
        timeout_period = 3.0
        while not service_online:
            try:
                rospy.wait_for_service(self.srv_landmarks_insert_topic, timeout_period)
                service_online = True
            except rospy.ROSException as e:
                rospy.logerr(f"Timeout waiting for service '{self.srv_landmarks_insert_topic}'")
                timeout_period = 10.0

        # send service request
        reqMsg = LandmarksInsertRequest()
        reqMsg.landmarks = landmarks
        try:
            response = self.proxy_landmarks_insert(reqMsg)
        except rospy.ServiceException as e:
            rospy.logerr("Service call failed: %s"%e)   


    def __nav_goals_to_dict(self, nav_goal_idx, nav_goals) -> dict:
        """ private method for converting Waypoints to python dict structure
        """

        data = {}
        data['landmarks_body_coords'] = 'null'
        
        data['landmarks_map_coords'] = []

        for goal in nav_goals:

            # [lanmark_id: int, description: str, position: [float, float, float]]
            
            lanmark_id = int(goal.name.split('_')[-1])
            description = str(goal.name)
            position = [float(goal.position.x), float(goal.position.y), float(goal.position.z)]

            waypoint = [lanmark_id, description, position]
            waypoint_str = yaml.dump(waypoint, default_flow_style=True)

            data['landmarks_map_coords'].append(waypoint_str)

        return data


    def update_nav_goal(self):

        if self.goal_type == "Waypoint":

            with self.waypoints_lock:
                waypoints = self.waypoints.copy()   # shallow copy
                current_waypoint_index = self.current_waypoint_index
            
            with self.nav_goals_lock:
                self.nav_goals = waypoints
                self.nav_goal_idx = current_waypoint_index

        elif self.goal_type == "Landmark":
            selected_landmark = self.get_selected_landmark()
            if selected_landmark is not None:
                
                with self.nav_goals_lock:
                    self.nav_goals = [self.landmark_to_waypoint(selected_landmark)]
                    self.nav_goal_idx = 0
            else:
                self.clear_nav_goals()
    
        elif self.goal_type == "Coordinate":
            goal = Waypoint()
            goal.name = "coordinate"

            with self.gui_goal_coordinate_lock:
                goal.position = copy.copy(self.gui_goal_coordinate) # shallow copy

            with self.nav_goals_lock:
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


    def get_nav_goal(self) -> Waypoint:
        """
        Returns the current nav goal (thread-safe)
        """
        with self.nav_goals_lock:
            if self.nav_goal_idx < 0 or self.nav_goal_idx >= len(self.nav_goals):
                nav_goal = None
            else:
                nav_goal = self.nav_goals[self.nav_goal_idx]

        return nav_goal

    
    def get_final_nav_goal(self) -> Waypoint:
        """
        Returns the final nav goal (thread-safe)
        This only differs from get_nav_goal when in waypoint mode with
        multiple waypoints specified.
        """
        with self.nav_goals_lock:
            if len(self.nav_goals) == 0:
                nav_goal = None
            else:
                nav_goal = self.nav_goals[-1]

        return nav_goal


    def get_remaining_nav_goals(self) -> List[Waypoint]:
        """
        Returns a list of the remaining nav goals to reach the final nav goal (thread-safe)
        This only returns more than one waypoint when in waypoint mode with
        multiple waypoints specified and the current waypoint is not the last waypoint.
        """
        with self.nav_goals_lock:
            if self.nav_goal_idx < 0 or self.nav_goal_idx >= len(self.nav_goals):
                nav_goals = None
            else:
                nav_goals = self.nav_goals[self.nav_goal_idx:]

        return nav_goals
    

    def get_nav_goal_pt(self) -> np.array:
        """
        Return the current nav goal position in map coordinates as a 3-element numpy vector
        """
        # get current nav goal
        nav_goal = self.get_nav_goal()
        if nav_goal is None:
            return None

        return np.array([nav_goal.position.x, nav_goal.position.y, nav_goal.position.z])


    def get_final_nav_goal_pt(self) -> np.array:
        """
        Return the final nav goal position in map coordinates as a 3-element numpy vector
        """
        # get current nav goal
        nav_goal = self.get_final_nav_goal()
        if nav_goal is None:
            return None

        return np.array([nav_goal.position.x, nav_goal.position.y, nav_goal.position.z])


    def get_remaining_nav_goal_pts(self) -> np.array:
        """
        Return the remaining nav goal positions in map coordinates as an 3xN numpy array
        """
        # get remaining nav goal waypoints
        nav_goals = self.get_remaining_nav_goals()
        if nav_goals is None:
            return None

        nav_goal_arr = np.zeros((3,len(nav_goals)))
        for i, nav_goal in enumerate(nav_goals):
            nav_goal_arr[0,i] = nav_goal.position.x
            nav_goal_arr[1,i] = nav_goal.position.y
            nav_goal_arr[2,i] = nav_goal.position.z
        return nav_goal_arr


    def get_last_pub_nav_goal(self) -> Waypoint:
        """
        Returns a shallow copy of the last published nav goal (thread-safe)
        """
        with self.last_pub_nav_goal_lock:
            nav_goal = copy.copy(self.last_pub_nav_goal)    # shallow copy
        return nav_goal


    def get_waypoints(self) -> List[Waypoint]:
        """
        Returns a shallow copied list of the current waypoints (thread-safe)
        """
        with self.waypoints_lock:
            waypoints = self.waypoints.copy()   # shallow copy
        return waypoints


    def get_landmarks(self):
        """
        Returns a shallow copied list of the current landmarks (thread-safe)
        """
        with self.landmarks_lock:
            landmarks = self.landmarks.copy()   # shallow copy
        return landmarks


    def get_path_for_feedback(self):
        """
        Returns a shallow copy of the path.
        For use with user feedback, the remaining waypoints are also appended to the end of the path 
        so that all remaining waypoints are represented; this also corrects for the path planner's
        tendency to terminate the planned path a couple feet from the final destination.
        """
        # copy path values asynchronously modified by other threads
        with self.path_plan_lock:
            if self.path_plan is None:
                path_plan = None    # set to None instead of np.copy(self.path_plan)
                                    # which would create a numpy ARRAY of None
            else:
                path_plan = np.copy(self.path_plan)   # shallow copy (but like deep copy for an array of literals)
            path_plan_last_update_time = self.path_plan_last_update_time

        if self.goal_straight_path_override:
            # override the computed path to follow a straight line to the next goal position
            # set the first position to the current position
            if path_plan is None:
                # get body position and look direction relative to map
                body_pos_map, body_look_dir_map = self.get_body_position_look_direction(self.get_T_map2body())
                body_pos = np.array((body_pos_map[0], body_pos_map[1], 0.0)) # set z-value to zero    
                # add current body position to path plan
                path_plan = body_pos.reshape(3,1) # reshape 1D vector to 2D array
            else:
                # drop all but first position from path plan since
                # the first position is already the current position
                path_plan = path_plan[:3,0].reshape(3,1)    # reshape to keep in 2D array form rather than 1D vector
        else:
            # path_plan may be None when navigation is initially started but the first output from
            # the path planner hasn't been received yet
            if path_plan is None:
                return None, None


        # append set of remaining waypoints to the path plan;
        # even if only one waypoint exists, we still want to append the final destination
        # since the path planner has a tendency to terminate the path a couple feet from the destination
        nav_goals = self.get_remaining_nav_goal_pts()
        if nav_goals is None:
            rospy.logerr("ERROR: no remaining nav goals exist for path feedback")
            return None, None
        else:
            nav_goals[2,:] = 0  # set z-values to zero
            path_plan = np.append(path_plan, nav_goals, 1)  # append as new columns

        return path_plan, path_plan_last_update_time


    def clear_nav_goals(self):
        with self.nav_goals_lock:
            self.nav_goals = []
            self.nav_goal_idx = -1


    def final_goal_reached(self):

        # get local copy of map to body transform
        T_map2body = self.get_T_map2body()
        if T_map2body is None:
            return

        # get body position and look direction relative to map
        body_pos_map, body_look_dir_map = self.get_body_position_look_direction(T_map2body)

        self.haptic.play_goal_pattern()
        self.audio.play_goal_audio(body_pos_map)

        self.vision_final_goal_reached = True
        self.pub_nav_final_goal_reached_signal.publish(EmptyMsg())
        
        self.stop_navigation()
        

    def start_navigation(self):
        """
        Starts/continues navigation based on the current goal index
        """

        if self.goal_type == "Waypoint":
            # auto-select first waypoint if no waypoint selected
            with self.waypoints_lock:
                if self.current_waypoint_index == -1:
                    self.current_waypoint_index = 0
                    waypoint_updated = True
                else:
                    waypoint_updated = False
            if waypoint_updated:
                self.publish_gui_waypoints()

        # enable navigation
        self.is_navigating = True
        self.publish_set_gui_settings()     # update GUI state

        self.update_nav_goal()              # update nav goal controller

        # launch nav controller
        self.pub_ugv_launch.publish(BoolMsg(True))
        # update logging signal
        self.pub_nav_starts_signal.publish(EmptyMsg())

        # initialize navigation recording
        # this only begins recording if user feedback is already enabled
        self.initialize_nav_stats()


    def stop_navigation(self):
        """
        Clears all ugv goals and stops navigation, keeping the current goal index
        """

        self.is_navigating = False
        self.is_nav_recording = False
        nav_stop_time = rospy.get_time()

        self.publish_set_gui_settings() # update GUI state
        
        self.publish_stop_ugv_goal()                    # update nav goal controller
        self.publish_nav_goals_visualization()          # update visualizations for nav goal
        self.publish_clear_trajectory()                 # update visualizations for path planning
        self.pub_nav_stops_signal.publish(EmptyMsg())   # update logging signal

        # publish nav statistics
        self.publish_nav_stats(nav_stop_time)
        # clear nav statistics for next time
        self.clear_nav_stats()


    def initialize_nav_stats(self):

        #
        # Note: is_nav_recording is initialized separately from is_navigating so that navigational
        #       recording begins once user feedback is enabled for human subject testing, rather than
        #       beginning when the navigation comes online; by delaying the start of navigational
        #       recording, it can be verified that navigation is working properly before starting
        #       the user feedback and recording
        #
        
        # before beginning navigational recording, system must be navigating 
        # and user feedback must be enabled 
        if not self.is_nav_recording and self.feedback_enable and self.is_navigating:
            # initialize traversed path
            #  (do this before setting is_navigating to True)
            with self.traversed_path_lock:
                self.traversed_path = Path()
                self.traversed_path_last_update_time = None
            # initialize nav variables
            self.nav_recording_start_time = rospy.get_time()
            self.nav_recording_start_pose = utility.T_to_PoseMsg(self.get_T_map2body())

            self.is_nav_recording = True

            print(f"\nNav Stats begin recording (starting time: {self.nav_recording_start_time})")


    def publish_nav_stats(self, nav_stop_time):

        with self.traversed_path_lock:
            traversed_path = copy.copy(self.traversed_path)
    
        if traversed_path is None:
            print(f"\nNav Stats: none recorded (perhaps user feedback was not enabled)\n\n")
            return
    
        # publish traversed path
        traversed_path.header.frame_id = "world"
        traversed_path.header.stamp = rospy.Time.from_sec(nav_stop_time)
        self.pub_traversed_path.publish(traversed_path)

        # publish nav statistics
        nav_stats = NavStats()
        # nav time
        nav_stats.header.stamp = rospy.Time.from_sec(nav_stop_time)
        nav_stats.nav_time = nav_stop_time - self.nav_recording_start_time
        # traversed distance
        nav_stats.traversed_distance = utility.integrate_total_path_length_2D(traversed_path)
        # optimal nav distance
        optimal_path = Path()
        starting_pose = PoseStamped()
        starting_pose.pose = self.nav_recording_start_pose
        optimal_path.poses.append(starting_pose)
        for waypoint in self.nav_goals:
            pose = PoseStamped()
            pose.pose.position.x = waypoint.position.x
            pose.pose.position.y = waypoint.position.y
            optimal_path.poses.append(pose)
        nav_stats.optimal_distance = utility.integrate_total_path_length_2D(optimal_path)
        self.pub_nav_stats.publish(nav_stats)

        print(f"\nNav Stats:\n{nav_stats}\n\n")


    def clear_nav_stats(self):
        with self.traversed_path_lock:
            self.traversed_path = None
            self.traversed_path_last_update_time = None
        self.nav_recording_start_time = None
        self.nav_recording_start_pose = None


    def close_rtabmap(self):
        """
        closes rtabmap , which stores the map in the database.
        """
    
        self.is_map_closed = True

        try:
            close_map_query = rospy.ServiceProxy('/rtabmap/close_rtabmap', Empty)
            close_map_query(EmptyRequest())
        except rospy.ServiceException as e:
            rospy.logerr("rtabmap service 'close_rtabmap' is not available : %s"%e)
            return


    def get_selected_landmark(self):

        with self.landmarks_lock:
            if self.selected_landmark_id is not None:
                for landmark in self.landmarks:
                    if landmark.landmarkId == self.selected_landmark_id:
                        return landmark
        return None


    def get_landmark_by_id(self, id):

        with self.landmarks_lock:
            for landmark in self.landmarks:
                if landmark.landmarkId == id:
                    return landmark
        return None


    def get_T_map2body(self):

        with self.T_map2body_lock:
            if self.T_map2body is not None:
                T_map2body = np.copy(self.T_map2body)   # shallow copy
            else:
                T_map2body = None
        return T_map2body


    def get_T_body2cam(self):

        if self.T_body2cam is None:
            T_cam2body = self.get_T_cam2body()
            if T_cam2body is not None:
                self.T_body2cam = tf.transformations.inverse_matrix(T_cam2body)
                #rospy.loginfo(f"self.T_body2cam = {self.T_body2cam}")
        # returns None if attempt to acquire transform failed
        return self.T_body2cam


    def get_T_cam2body(self):
        # get the static base to camera transformation if not already acquired
        if self.T_cam2body is None:
            try:
                self.BaseToCamTransformSrv = rospy.ServiceProxy("/rtabmap/baseToCam_Transform", BaseToCamTransform)
                baseToCamReq = BaseToCamTransformRequest()
                baseToCamRes = self.BaseToCamTransformSrv(baseToCamReq)
                if baseToCamRes.status: 
                    translationMsg = baseToCamRes.T_cam_base.translation
                    trans_cam_base = np.array([[translationMsg.x], 
                                            [translationMsg.y], 
                                            [translationMsg.z]])
                    q = baseToCamRes.T_cam_base.rotation
                    self.T_cam2body = tf.transformations.quaternion_matrix(np.array([q.x, q.y, q.z, q.w]))
                    self.T_cam2body[0:3,3:] = trans_cam_base

            except rospy.ServiceException as e:
                rospy.logerr("processVisualFeedbackOverlays camToBase Transfrom request Failed : %s"%e)

        # will return None if attempt to acquire transform failed
        return self.T_cam2body


    def update_waypoints_with_landmark_positions(self, waypoints: List[Waypoint], lock=None, update_gui=False):
        """
        Modifies the provided waypoints list in place
        """
        if lock:
            lock.acquire()

        waypoints_updated = False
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
                        waypoints_updated = True
        if lock:
            lock.release()

        if update_gui and waypoints_updated:
            self.publish_gui_waypoints()
    
    
    def update_nav_goals_and_waypoints_with_landmark_positions(self):

        # update landmark positions in waypoints
        self.update_waypoints_with_landmark_positions(self.waypoints, self.waypoints_lock) #, update_gui=True)

        # update landmark positions in nav goals
        if self.goal_type == "Waypoint":
            waypoints = self.get_waypoints()
            
            with self.nav_goals_lock:
                self.nav_goals = waypoints
            self.publish_nav_goals_visualization()

        elif self.goal_type == "Landmark" and self.get_selected_landmark() is not None:
            selected_landmark = self.get_selected_landmark()
            
            with self.nav_goals_lock:
                self.nav_goals = [self.landmark_to_waypoint(selected_landmark)]
            self.publish_nav_goals_visualization()
        
        # publish new nav goal to nav controller if position has changed by a sizable amount
        # from the last time the nav goal was published
        if self.is_navigating:
            new_nav_goal = self.get_nav_goal()
            last_pub_nav_goal = self.get_last_pub_nav_goal()
            if last_pub_nav_goal is not None and new_nav_goal is not None:
                nav_change = sqrt(
                    (last_pub_nav_goal.position.x - new_nav_goal.position.x)**2 + 
                    (last_pub_nav_goal.position.y - new_nav_goal.position.y)**2 + 
                    (last_pub_nav_goal.position.z - new_nav_goal.position.z)**2
                )
                if nav_change > 0.15:
                    self.publish_ugv_goal()


    def get_body_position_look_direction(self, T_new2body):
        """
        Get body position and look direction in new coordinate frame
        where look direction is along the x-axis in the body frame
        """

        # extract translation
        body_pos = T_new2body[:3,3]
        # extract look direction
        body_look_dir = T_new2body[:3,:3].dot(np.array((1,0,0)))
        return body_pos, body_look_dir


    def get_body_up_direction(self, T_new2body):
        """
        Get body up direction in new coordinate frame
        where look direction is along the x-axis in the body frame
        """

        # extract up direction
        body_up_dir = T_new2body[:3,:3].dot(np.array((0,0,1)))
        return body_up_dir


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


    def get_landmarks_in_map_frame(self):

        # copy landmark data
        with self.landmarks_lock:
            landmarks = self.landmarks.copy()   # shallow copy
            selected_landmark_id = self.selected_landmark_id
        
        # selected landmark
        selected_landmarks = []
        if selected_landmark_id is not None:
            # find selected landmark in landmark list
            for i, landmark in enumerate(landmarks):
                if landmark.landmarkId == selected_landmark_id:
                    selected_landmarks.append(landmark)
            # handle selected landmark not found condition
            if len(selected_landmarks) == 0:
                rospy.logerr(f"CoreNode: selected landmark does not exist in landmarks list (selected landmark id {selected_landmark_id}")

        return (landmarks, selected_landmarks)


    def get_landmark_offsets_in_map_frame(self, body_pos_map):

        # copy landmark data
        with self.landmarks_lock:
            landmarks = self.landmarks.copy()   # shallow copy
            selected_landmark_id = self.selected_landmark_id

        # get landmark offsets in map frame
        # specified as offset vector (x,y,z)
        landmark_offsets_map = []
        landmark_distances_map = []
        for landmark in landmarks:

            landmark_location = np.array([
                landmark.landmarkPose_WorldCoords.translation.x,
                landmark.landmarkPose_WorldCoords.translation.y,
                landmark.landmarkPose_WorldCoords.translation.z])
            
            landmark_offset = np.subtract(landmark_location, body_pos_map)
            landmark_offsets_map.append(landmark_offset)
            landmark_distances_map.append(np.linalg.norm(landmark_offset))
        
        # selected landmark
        selected_landmark_offsets_map = []
        selected_landmark_distances_map = []
        if selected_landmark_id is not None:
            # find selected landmark in landmark list
            for landmark in landmarks:
                if landmark.landmarkId == selected_landmark_id:

                    landmark_location = np.array([
                        landmark.landmarkPose_WorldCoords.translation.x,
                        landmark.landmarkPose_WorldCoords.translation.y,
                        landmark.landmarkPose_WorldCoords.translation.z])

                    landmark_offset = np.subtract(landmark_location, body_pos_map)
                    selected_landmark_offsets_map.append(landmark_offset)
                    selected_landmark_distances_map.append(np.linalg.norm(landmark_offset))
            # handle selected landmark not found condition
            if len(selected_landmark_offsets_map) == 0:
                rospy.logwarn(f"CoreNode: selected landmark does not exist in landmarks list (selected landmark id {selected_landmark_id}")

        return (landmark_offsets_map, landmark_distances_map, selected_landmark_offsets_map, selected_landmark_distances_map)


    def get_selected_landmark_offsets_in_map_frame(self, body_pos_map):

        # copy landmark data
        with self.landmarks_lock:
            landmarks = self.landmarks.copy()   # shallow copy
            selected_landmark_id = self.selected_landmark_id

        # selected landmark
        selected_landmark_offsets_map = []
        selected_landmark_distances_map = []
        if selected_landmark_id is not None:
            # find selected landmark in landmark list
            for landmark in landmarks:
                if landmark.landmarkId == selected_landmark_id:
                    
                    landmark_location = np.array([
                        landmark.landmarkPose_WorldCoords.translation.x,
                        landmark.landmarkPose_WorldCoords.translation.y,
                        landmark.landmarkPose_WorldCoords.translation.z])

                    landmark_offset = np.subtract(landmark_location, body_pos_map)
                    selected_landmark_offsets_map.append(landmark_offset)
                    selected_landmark_distances_map.append(np.linalg.norm(landmark_offset))
            # handle selected landmark not found condition
            if len(selected_landmark_offsets_map) == 0:
                rospy.logwarn(f"CoreNode: selected landmark does not exist in landmarks list (selected landmark id {selected_landmark_id})")

        return (selected_landmark_offsets_map, selected_landmark_distances_map)


    def get_pt_offset_in_map_frame(self, pt_map, body_pos_map):

        pt_offset_map = np.subtract(pt_map, body_pos_map)
        pt_distance = np.linalg.norm(pt_offset_map)
        
        return (pt_offset_map, pt_distance)


    def get_horiz_path_angle(self, path, body_pos, body_look_dir, thresh):

        path_offset = path[:3, 1] - body_pos

        path_offset[2] = 0
        body_look_dir[2] = 0

        path_offset = path_offset/np.linalg.norm(path_offset)
        body_look_dir = body_look_dir/np.linalg.norm(body_look_dir)

        theta = np.degrees(np.arccos(np.dot(path_offset, body_look_dir)))
        cross = np.cross(path_offset, body_look_dir)

        if cross[2] < 0:
            theta = -theta
        


    # def obstacles_local_map_callback(self, msg: ObstaclesLocalMap):
    #     T_map2body = self.get_T_map2body()
    #     if T_map2body is None:
    #         #rospy.logwarn("obstacles_local_map_callback(): T_map2body is None, skipping processing ")
    #         return
    #     t_map2body = T_map2body[:3,3]
    #     with self.component_lock:
    #         self.closest_component_map.clear()
    #         # self.all_component_points.clear()
    #         for point, component_label in zip(msg.point_cloud.points, msg.point_connected_component):
    #             # self.all_component_points.append(point)
    #              #np.array([self.closest_component_map[component_label].x, self.closest_component_map[component_label].y, self.closest_component_map[component_label].z])
    #             point_np = np.array([point.x, point.y, point.z])
    #             if component_label in self.closest_component_map:
    #                 closest_point_np = self.closest_component_map[component_label]
    #                 closest_point_distance = np.linalg.norm(closest_point_np - t_map2body)
    #                 curr_point_distance = np.linalg.norm(point_np - t_map2body)
    #                 self.closest_component_map[component_label] = self.closest_component_map[component_label] if closest_point_distance < curr_point_distance else point_np
    #             else:
    #                 self.closest_component_map[component_label] = point_np   
    #         self.closest_component_list = list(self.closest_component_map.values())
    #         self.closest_component_list.sort(key=lambda point:np.linalg.norm(point - t_map2body))
    #         # self.all_component_points.sort(key=lambda point:np.linalg.norm(np.array([point.x, point.y, point.z]) - t_map2body))
    #         # print(list(map(lambda point:np.linalg.norm(np.array([point.x, point.y, point.z]) - t_map2body), self.closest_component_list)))
    #         # print(list(map(lambda point:np.linalg.norm(np.array([point.x, point.y, point.z]) - t_map2body), self.all_component_points)))

    # def check_goal_reached(self, thresh= 0.10):
    #     curr_pos_x_y = T_map2body[0:2, 3]
    #     current_goal_pose = np.array([self.current_goal.pose.pose.position.x, self.current_goal.pose.pose.position.y]) 
    #     dir_to_end_goal= current_goal_pose - curr_pos_x_y
    #     dist = np.linalg.norm(dir_to_end_goal)
    #     if dist <= thresh:
    #         return True
    #     else:
    #         return False
        


    #-------------------------
    #
    # These routines for on-demand restart of the path planner are unused;
    # they were unable to relaunch path planner consistently
    # (generally would get stuck when relaunching a node)
    #
    def restart_path_planner_callback(self, msg: EmptyMsg):
        rospy.logwarn("restart_path_planner_callback()")
        with self.restart_path_planner_flag_lock:
            self.restart_path_planner_flag = True


    def restart_path_planner(self):

        #
        # NOTE: in cpython, this must be called from the main thread (not a callback thread)
        #       in order to avoid the error: "Value Error: signal only works in main thread"
        #         

        # ROS nodes corresponding to the RTK path planner include:
        #
        #   /device_base/device_base_interface_node
        #   /device_base/device_base_state_publisher
        #   /device_base/device_base_controller_node
        #   /device_base/ugv_odometry_estimator_node
        #
        #       where "device_base" is the value of the "/platform_names" parameter
        #

        # This launch file method works when only core is running, but fails
        # to execute properly when RTabMap is running
        if True:   # launch file method

            restart_nav = self.is_navigating
            
            # set internal state to stop navigation
            if self.is_navigating:
                rospy.logwarn("stopping navigation")
                self.stop_navigation()

            # stop the path planner nodes that are still running:
            platform_name = rospy.get_param('/platform_names', 'device_base')
            node_namespace = platform_name
            node_names = [
                platform_name + '_controller_node',
                platform_name + '_interface_node',
                platform_name + '_state_publisher',
                'ugv_odometry_estimator_node'
            ]
            node_full_names = ['/' + node_namespace + '/' + node_name for node_name in node_names]
            nodes_list = rosnode.get_node_names()
            for node in nodes_list:
                if node in node_full_names:
                    rospy.logwarn(f'Killing node: {node}')
                    rosnode.kill_nodes([node])
            rospy.logwarn("sleep")
            time.sleep(2)

            # launch the path planner launch file
            uuid = roslaunch.rlutil.get_or_generate_uuid(None, False)
            roslaunch.configure_logging(uuid)
            package = 'navmap_core'
            launch_file = 'rtk.launch'
            roslaunch_file = roslaunch.rlutil.resolve_launch_arguments([package, launch_file])
            
            rospy.logwarn(f'Prepping launch file')
            launch = roslaunch.parent.ROSLaunchParent(uuid, roslaunch_file)
            #launch = roslaunch.parent.ROSLaunchParent(uuid, ["/home/haier/catkin_ws/src/testapi/launch/test_node.launch"])
            rospy.logwarn(f'Executing launch file: {package} {launch_file} ...')
            launch.start()
            rospy.logwarn("...launch file started")
            #rospy.sleep(3)
            #launch.shutdown()

            time.sleep(1)
            # restart navigation if it was running before
            if restart_nav:
                rospy.loginfo(f'Restarting navigation')
                self.start_navigation()


        # This single-node method does not work consistently; sometimes the
        # node starts and sometimes it doesn't
        if False:    # single-node method

            #
            # Generally, it is the "device_base_controller_node" that crashes,
            # so lets begin by just attempting to restart this node
            #
            restart_nav = self.is_navigating
            
            # set internal state to stop navigation
            if self.is_navigating:
                self.stop_navigation()

            # stop the path planner controller node if it is running:
            platform_name = rospy.get_param('/platform_names', None)
            node_namespace = platform_name
            node_name = platform_name + '_controller_node'
            node_full_name = '/' + node_namespace + '/' + node_name
            nodes_list = rosnode.get_node_names()
            for node in nodes_list:
                if node == node_full_name:
                    rospy.logwarn(f'Killing node: {node}')
                    rosnode.kill_nodes([node])
                    time.sleep(2)

            # restart the path planner controller node
            package = 'ugv_controller'
            executable = 'ugv_controller_node'
            node_args = 'ugv_name:=' + platform_name
            node = roslaunch.core.Node(package, executable, 
                                    name=node_name,
                                    namespace=node_namespace,
                                    args=node_args)
            launch = roslaunch.scriptapi.ROSLaunch()
            launch.start()
            rospy.loginfo(f'Restarting path planner node: {node_full_name}')
            process = launch.launch(node)
            if process.is_alive() is True:
                rospy.loginfo(f'Path planner node {node_full_name} is running')
            else:
                rospy.logerr(f'Node {node_full_name} failed to start')
            #process.stop()
            time.sleep(1)

            # restart navigation if it was running before
            if restart_nav:
                rospy.loginfo(f'Restarting navigation')
                self.start_navigation()
            

        # This multi-node method also gets stuck during node launch
        if False:   # multi-node method

            restart_nav = self.is_navigating
            
            # set internal state to stop navigation
            if self.is_navigating:
                rospy.logwarn("stopping navigation")
                self.stop_navigation()

            # stop the path planner nodes that are still running:
            platform_name = rospy.get_param('/platform_names', 'device_base')
            node_namespace = platform_name
            node_names = [
                platform_name + '_interface_node',
                platform_name + '_state_publisher',
                platform_name + '_controller_node',
                'ugv_odometry_estimator_node'
            ]
            node_full_names = ['/' + node_namespace + '/' + node_name for node_name in node_names]
            nodes_list = rosnode.get_node_names()
            for node in nodes_list:
                if node in node_full_names:
                    rospy.logwarn(f'Killing node: {node}')
                    rosnode.kill_nodes([node])
            rospy.logwarn("sleep")
            rospy.sleep(2)
            rospy.logwarn("wakeup")
            #time.sleep(2)

            # restart the path planner nodes
            packages = [
                'ugv_interface',
                'robot_state_publisher',
                'ugv_controller',
                'ugv_estimator'
            ]
            executables = [
                'ugv_interface_node',
                'robot_state_publisher',
                'ugv_controller_node',
                'ugv_odometry_estimator_node'
            ]
            node_args = [
                'ugv_name:=' + platform_name,
                '',
                'ugv_name:=' + platform_name,
                ''
            ]
            remap_args = [
                None,
                [('robot_description','/'+platform_name+'/robot_description'), ('joint_states','/'+platform_name+'/joint_states')],
                None,
                None
            ]
            rospy.logwarn("build launch")
            launch = roslaunch.scriptapi.ROSLaunch()
            rospy.logwarn("start launch")
            launch.start()
            for package, exec, node_name, args, remap_args in zip(packages,executables,node_names,node_args,remap_args):
                rospy.logwarn(f'build node {node_name}')
                node = roslaunch.core.Node(package, exec, 
                                    name=node_name,
                                    namespace=node_namespace,
                                    args=args,
                                    remap_args=remap_args)
                node_full_name = '/'+platform_name+'/'+node_name
                rospy.logwarn(f'Launching node: {node_full_name}')
                process = launch.launch(node)
                if process.is_alive() is True:
                    rospy.logwarn(f'Node {node_full_name} is running')
                else:
                    rospy.logerr(f'Node {node_full_name} failed to start')
                #process.stop()

            rospy.sleep(2)

            # restart navigation if it was running before
            if restart_nav:
                rospy.loginfo(f'Restarting navigation')
                self.start_navigation()

        rospy.logwarn('done')
    #-------------------------


    ###----------------------###
    ### DEPRECATED Functions ###
    ###----------------------###

    def obstacle_frame_data_callback(self, msg):
        """
        DEPRECATED: this method has not been maintained with the latest code updates;
                    it calls processVisionOverlaysOnROI which has been replaced by a
                    full scene overlay method to support rotated ROI
        """

        #rospy.logwarn("obstacle_frame_data_callback() is deprecated")

        # Mode: MAP_OBSTACLE
        if self.vision.mode is VisionMode.MAP_OBSTACLE:
            
            # compute obstacle image from map data
            image = self.vision.process_map_obstacles_filter(msg)

            # process landmark and goal overlays
            self.processVisionOverlaysOnROI(image)
            
            # publish vision feedback image
            self.vision.sendVisionFeedback(image, rospy.Time.now())


    def processVisionOverlaysOnROI(self, stimImg):
        """
        This routine processes vision feedback overlays for a pre-cropped ROI image

        WARNING: this routine does not support a rotated ROI that is not horizontal to the
                 ground plane; it is better to use the routine for a full image overlay (processVisionOverlays)
                 and then extract the ROI from there, which supports any ROI orientation

        DEPRECATED: this method has not been maintained with the latest code updates;
                    it is replaced by processVisionOverlays()

        Params
            stimImg   stimulation image cropped and downscaled 
        """
        
        # get the current transformation from body to map coordinates
        T_map2body = self.get_T_map2body()
        if T_map2body is None:
            return
        
        # get body position and look direction relative to map
        body_pos_map, body_look_dir_map = self.get_body_position_look_direction(T_map2body)

        # ---------------
        # Nav Goal

        if self.vision.show_goal_mode != 'None':
            # get nav goal offset relative to map
            goal_offset_map, goal_distance_map = self.get_pt_offset_in_map_frame(self.get_nav_goal_pt(), body_pos_map)

            # process nav goal overlay
            #rospy.logwarn(f"goal_distance_map {goal_distance_map} goal_offset_map {goal_offset_map}")
            if goal_distance_map is not None and goal_offset_map is not None:
                with self.path_plan_lock:
                    path_plan = np.copy(self.path_plan)  # path_plan[0:3,:]
                self.vision.overlay_nav_goal_on_roi(stimImg, body_look_dir_map, goal_offset_map, goal_distance_map, path_plan)

        # ---------------
        # Landmarks

        # get landmark offsets relative to map
        landmark_offsets_map, landmark_distances_map, \
        selected_landmark_offsets_map, selected_landmark_distances_map = self.get_landmark_offsets_in_map_frame(body_pos_map)

        # select what landmarks to display
        if self.vision.show_landmark_mode == 'All':
            landmark_offsets = landmark_offsets_map
            landmark_distances = landmark_distances_map
        elif self.vision.show_landmark_mode == 'Selected':
            landmark_offsets = selected_landmark_offsets_map
            landmark_distances = selected_landmark_distances_map
        elif self.vision.show_landmark_mode == 'None':
            landmark_offsets = []
            landmark_distances = []
        else: assert(False)

        # process landmark overlay
        self.vision.overlay_landmarks_on_roi(stimImg, body_look_dir_map, landmark_offsets, landmark_distances)



if __name__ == '__main__':
    #rospy.wait_for_service('/rtabmap/selected_landmarks')
    #rospy.wait_for_service('/rtabmap/landmarks_available')

    core = CoreNode()
            
    rospy.spin()

    # # The code below was used instead of rospy.spin() to enable relaunching
    # # the path planner on-demand, however it never worked consistently
    # # and this has been abandoned
    # rate = rospy.Rate(2)
    # while not rospy.is_shutdown():
    #     rate.sleep()
    #     # check if path planner needs a restart
    #     with core.restart_path_planner_flag_lock:
    #         if core.restart_path_planner_flag is True:
    #             rospy.logwarn("restart_path_planner_flag is True")
    #             core.restart_path_planner_flag = False
    #             # restart path planner
    #             core.restart_path_planner()

    core.shutdown()
    