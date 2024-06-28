#!/usr/bin/env python

# Python Imports
from enum import Enum
from openal import audio, al, loaders

import time
import math
from typing import List, Tuple
from threading import Lock
from itertools import zip_longest
import numpy as np
import cv2
import heapq

import rospy
from cv_bridge import CvBridge
from tf import transformations
from geometry_msgs.msg import Point
from sensor_msgs.msg import PointCloud, Image, CompressedImage
from std_msgs.msg import Empty

from core.srv import PlayAudioSrv, PlayAudioSrvRequest, PlayAudioSrvResponse
from core.msg import Audio3D, AudioSource, AudioListener, PlayAudio, AudioPhrase, AudioPhraseSegment
from rtabmap_ros.msg import ObstacleMapData, ObstaclesBBXMapData, ObstaclesLocalMap
from rtabmap_ros.srv import *


class ObstacleAlertPrefix(Enum):
    NONE = 1
    DING = 2
    VOCAL = 3

class ZoneElement:
    def __init__(self, point_body=None, square_distance=None, point_heading=None, point_map=None):
        self.point_map = point_map
        self.point_body = point_body
        self.square_distance = square_distance
        self.point_heading = point_heading

class AudioFeedback:
    """
    The class contains state information and processing routines used
    by CoreNode for audio feedback.
    """

    meters_to_ft = 3.28084
    ft_to_meters = 0.3048

    def __init__(self):
        #try https://docs.panda3d.org/1.10/python/programming/audio/3d-audio

        self.cv_bridge = CvBridge()

        # mapping of landmarkID to object wav file
        self.object_text_map = {
            5 : "chair",
            13 : "monitor",
            10 : "table",
            2 : "laptop",
            12 : "bed", 
            9 : "pillow",
            3 : "piano"
        }


        ## ------_ HST Settings -------- ##

        # Obstacle Test
        self.enable_path_guidance = False   # used externally
        
        # Nav Test
        #self.enable_path_guidance = True   # used externally

        ## ------_ HST Settings -------- ##


        # Application Parameters
        self.one_shot_debug = False

        self.enable_feedback = False        # used externally
        self.enable_obstacle_alert = True   # used externally
        #self.enable_path_guidance = True   # used externally
        self.feedback_update_rate = 10       # used externally
        self.announce_far_obstacles = False

        self.set_obstacle_alert_prefix(ObstacleAlertPrefix.NONE)
        
        self.path_length_announcement_intervals_ft = [10,25,50,100]
        self.announce_path_length_interval_values_only = True   # setting this to True is useful for prerecording
                                                                # path length announcements so that an internet connection
                                                                # to tts service is not needed in realtime
        self.split_generated_text = False           # if true then textual phrases will be split into small parts;
                                                    # this allows pregenerated audio to be stored more compactly and
                                                    # pieced together to form phrases, but causes phrases to sound robotic
        self.split_text_clip_end_seconds = 0.31     # amount of time to remove from the end of text-generated audio segments
                                                    # when piecing together segments to form phrases to remove delays between segments

        self.obstacle_announce_only_closest = False
        self.obstacle_limit_closest_to_announcement_range = False
        self.obstacle_announce_range_from_center_near_deg = 90
        self.obstacle_announce_range_from_center_far_deg = 45
        self.obstacle_announce_distance_near_ft = 1.5
        self.obstacle_announce_distance_far_ft = 6
        self.obstacle_clear_distance_near_ft = 6
        self.obstacle_clear_distance_far_ft = 10
        self.obstacle_clearance_angle_deg = 30
        self.obstacle_clearance_distance_near_ft = 2.0
        self.obstacle_clearance_distance_far_ft = 3
        

        # Application State
        self.playing = False  # used externally
        self.audio_playing_lock = Lock()
        self.reannounce_obstacles = False
        self.reannounce_obstacles_lock = Lock()
        self.reannounce_path_guidance = False
        self.reannounce_path_guidance_lock = Lock()
        
        self.obstacles_near_announced_map = []
        self.obstacles_far_announced_map = []
        self.landmark_last_process_time = time.time()
        self.landmark_Id_to_distance_map = {}
        self.landmark_announce_count = 0
        self.last_announced_path_length_ft = None
        self.last_audio_service_offline_warning = None

        # ROS publishers
        self.pub_audio_listener = rospy.Publisher("/feedback/audioListener", AudioListener, queue_size=1)
        self.pub_play_audio = rospy.Publisher("/feedback/playAudio", PlayAudio, queue_size=1)
        self.pub_local_obstacle_map_image = rospy.Publisher("/core/local_obstacle_map_image", CompressedImage, queue_size=1)
        self.pub_local_obstacle_map_image_count = 0
        #self.pubFeedbackAudio3D = rospy.Publisher("/feedback/audio3d", Audio3D, queue_size=1)
        #self.pubAudioSource = rospy.Publisher("/feedback/audioSource", AudioSource, queue_size=1)

        # ROS service queries
        self.play_audio_srv_topic = '/feedback/playAudioSrv'
        self.play_audio_query = rospy.ServiceProxy(self.play_audio_srv_topic, PlayAudioSrv)

        # ROS subscribers
        rospy.Subscriber("/core_gui/reannounce_obstacles", Empty, self.reannounce_obstacles_callback, queue_size=1)
        rospy.Subscriber("/core_gui/reannounce_path_guidance", Empty, self.reannounce_path_guidance_callback, queue_size=1)



    ### ROS Callbacks

    def reannounce_obstacles_callback(self, msg):
        self.set_reannounce_obstacles()

    def reannounce_path_guidance_callback(self, msg):
        self.set_reannounce_path_guidance()

    def set_obstacle_alert_prefix(self, mode: ObstacleAlertPrefix):
        if mode == ObstacleAlertPrefix.NONE:
            self.obstacle_alert_type = None
            self.obstacle_alert_sound_singular = None
            self.obstacle_alert_sound_plural = None
            self.obstacle_alert_volume_adjust_db = None
            self.obstacle_alert_clip_end_seconds = None
        elif mode == ObstacleAlertPrefix.DING:
            self.obstacle_alert_type = 'audio_file'
            self.obstacle_alert_sound_singular = "notification_sound_1_short.mp3"
            self.obstacle_alert_sound_plural = "notification_sound_1_short.mp3"
            self.obstacle_alert_volume_adjust_db = 5.0
            self.obstacle_alert_clip_end_seconds = 0.0
        elif mode == ObstacleAlertPrefix.VOCAL:
            self.obstacle_alert_type = 'text'
            self.obstacle_alert_sound_singular = "Obstacle"
            self.obstacle_alert_sound_plural = "Obstacles"
            self.obstacle_alert_volume_adjust_db = 0.0
            self.obstacle_alert_clip_end_seconds = self.split_text_clip_end_seconds
        else:
            rospy.logerr("Invalid obstacle alert prefix")

    def set_reannounce_obstacles(self):
        with self.reannounce_obstacles_lock:
            self.reannounce_obstacles = True

    def clear_reannounce_obstacles(self):
        with self.reannounce_obstacles_lock:
            self.reannounce_obstacles = False

    def set_reannounce_path_guidance(self):
        with self.reannounce_path_guidance_lock:
            self.reannounce_path_guidance = True

    def clear_reannounce_path_guidance(self):
        with self.reannounce_path_guidance_lock:
            self.reannounce_path_guidance = False


    def update_listener_position(self, body_pos_map, body_look_dir_map, body_up_dir_map):

        listener_msg = AudioListener()
        
        orientation = [
            body_look_dir_map[0],
            body_look_dir_map[1],
            body_look_dir_map[2],
            body_up_dir_map[0],
            body_up_dir_map[1],
            body_up_dir_map[2]
        ]

        velocity = [0,0,0]

        listener_msg.position = body_pos_map
        listener_msg.orientation = orientation
        listener_msg.velocity = velocity

        self.pub_audio_listener.publish(listener_msg)


    def process_path(self, path):
        """
        path    numpy array (2xn) with (x,y) values
        """

        # only process if audio service is online
        if not self.audio_service_is_online():
           return

        if path is None or not self.enable_path_guidance:
            self.last_announced_path_length_ft = None
            return

        path_length = self.get_path_length(path)
        path_length_ft = round(path_length * self.meters_to_ft)
        
        path_set_to_interval = False
        announce_path = False
        with self.reannounce_path_guidance_lock:
            if self.reannounce_path_guidance:
                announce_path = True
                self.reannounce_path_guidance = False
            else:
                if self.last_announced_path_length_ft is None:
                    # always announce initial path length
                    announce_path = True
                else:
                    # otherwise only announce if we crossed a path announcement interval
                    for interval in self.path_length_announcement_intervals_ft:
                        if path_length_ft <= interval and self.last_announced_path_length_ft > interval:
                            if self.announce_path_length_interval_values_only:
                                path_length_ft = interval
                            announce_path = True
                            break

        if announce_path:
            announce_path_greater_than = False
            if self.announce_path_length_interval_values_only:
                for interval in reversed(self.path_length_announcement_intervals_ft):
                    if path_length_ft == interval:
                        break
                    if path_length_ft > interval:
                        # the first path announcement will typically not match an interval value
                        # so we just say it is greater than the nearest smaller interval value
                        path_length_ft = interval
                        announce_path_greater_than = True
                        break

            path_position = path[:3,1]
            self.announce_path_length(path_length_ft, path_position, announce_path_greater_than)

            self.last_announced_path_length_ft = path_length_ft


    def process_local_obstacle_map(self, obstacles_map_2d: np.ndarray, bodyOrigin_map_2d: np.ndarray, Rz_map_body: np.ndarray,
                                   grid_width: int, grid_height: int, grid_resolution_per_meter: float, publish_obstacle_map: bool) -> None:
        """
        obstacles_map_2d    numpy array (num_pts x 2)
                            local obstacle points in the x-y plane wrt 2D map coordinates
        obstacles_body_2d   numpy array (num_pts x 2)
                            local obstacle points in the x-y plane wrt 2D body coordinates
                            (i.e., coordinate frame is cenetered on the body origin 
                            and has same yaw as body frame)
                            Axis Alignment:  x: forward, y: left
        bodyOrigin_map_2d   numpy array (1 x 2)
                            location of the body origin specified in map coordinates
        Rz_map_body         2D rotation from map to body coordinates for row-formatted vectors
                            (for column-formatted vectors, this rotation transform in the reverse from body to map coordinates)
        """
        
        # only process if audio service is online
        if not self.audio_service_is_online():
           return

        if self.one_shot_debug: rospy.logwarn(f"grid size: {grid_width}x{grid_height}, distance_per_grid_pixel (ft): {(1/grid_resolution_per_meter)*self.meters_to_ft}")

        # convert distance thresholds to meters
        announce_square_distance_near = (self.obstacle_announce_distance_near_ft * self.ft_to_meters) ** 2
        announce_square_distance_far = (self.obstacle_announce_distance_far_ft * self.ft_to_meters) ** 2
        clearance_square_distance_near = (self.obstacle_clearance_distance_near_ft * self.ft_to_meters) ** 2
        clearance_square_distance_far = (self.obstacle_clearance_distance_far_ft * self.ft_to_meters) ** 2
        clear_square_distance_near = (self.obstacle_clear_distance_near_ft * self.ft_to_meters) ** 2
        clear_square_distance_far = (self.obstacle_clear_distance_far_ft * self.ft_to_meters) ** 2

        # divide the local space into directional "o'clock" zones (30 deg zones)
        # to compute the number of zones on one side of center, subtract 15 deg 
        # to account for half of the central zone
        max_obstacle_announce_range_from_center_deg = max(self.obstacle_announce_range_from_center_near_deg, self.obstacle_announce_range_from_center_far_deg)
        num_zones_each_side = int((max_obstacle_announce_range_from_center_deg - 15) // 30)
        partial_end_zone_width = (max_obstacle_announce_range_from_center_deg - 15) % 30
        if partial_end_zone_width > 5:
            # add additional end-zones when the announcement range extends at least
            # 5 degrees into partial ending zone regions
            num_zones_each_side = num_zones_each_side + 1
        # else: for partial end zones that have less than 5 degree overlap, these partial end-zone 
        #       regions are merged with the last complete zones at the boundaries, forming slightly
        #       oversized end-zones
        zone_origin_offset_from_center = num_zones_each_side * 30 + 15
        num_zones = num_zones_each_side * 2 + 1  # zones on each side + center zone

        if self.one_shot_debug:
            print(f"announce_square_distance_near {announce_square_distance_near}, announce_square_distance_far {announce_square_distance_far}")

        #
        # Process previously announced obstacle points:
        #
        #  1. compute the local point parameters (body coordinate, heading, and distance)
        #  2. clear points from the announcment histories that have become too distant
        #  3. categorize the points by announcement zone, finding the closest point in each zone
        #
        near_zones = [[] for i in range(num_zones)] # don't do [[]] * num_zones (it puts the same list object at all element positions)
        far_zones = [[] for i in range(num_zones)]
        near_zones_closest_index = [None] * num_zones
        far_zones_closest_index = [None] * num_zones
        near_unzoned = []
        far_unzoned = []
        near_points_announced_body = []
        far_points_announced_body = []
        tmp_near_pts_map = []   # tmp lists support element removal
        tmp_far_pts_map = []

        # near announcement history
        for point_map in self.obstacles_near_announced_map:

            # 1. compute point parameters
            point_body = np.matmul((point_map - bodyOrigin_map_2d), Rz_map_body) # use left matrix multiplication for row-vector format
            square_distance = np.sum(point_body**2)
            point_heading_deg = self.heading_from_bodypoint2d(point_body)
            zoneElement = ZoneElement(point_body, square_distance, point_heading_deg, point_map)

            # 2. clear distant points from announcement history
            if square_distance > clear_square_distance_near:
                # skip point
                # transfer to far announcement history to retain a far memory of this announcment
                self.obstacles_far_announced_map.append(point_map)
                continue
            else:
                # keep point
                tmp_near_pts_map.append(point_map)
                near_points_announced_body.append(point_body)

            # 3. categorize points by zone and find the closest point for each zoned region
            if abs(point_heading_deg) > self.obstacle_announce_range_from_center_near_deg:
                # add point to unzoned region
                near_unzoned.append(zoneElement)
            else:
                # add point to zone
                zone_index = (point_heading_deg + zone_origin_offset_from_center) // 30
                zone_index = int(min(max(0, zone_index), num_zones-1)) # bound for edge conditions and for end-zone expansion
                near_zones[zone_index].append(zoneElement)
                # update the closest point index for this zone
                if near_zones_closest_index[zone_index] is None or square_distance < near_zones[zone_index][near_zones_closest_index[zone_index]].square_distance:
                    near_zones_closest_index[zone_index] = len(near_zones[zone_index])-1

        # far announcement history
        for point_map in self.obstacles_far_announced_map:

            # 1. compute point parameters
            point_body = np.matmul((point_map - bodyOrigin_map_2d), Rz_map_body) # use left matrix multiplication for row-vector format
            square_distance = np.sum(point_body**2)
            point_heading_deg = self.heading_from_bodypoint2d(point_body)
            zoneElement = ZoneElement(point_body, square_distance, point_heading_deg, point_map)

            # 2. clear distant points from announcement history
            if square_distance > clear_square_distance_far:
                # skip point
                continue
            else:
                # keep point
                tmp_far_pts_map.append(point_map)
                far_points_announced_body.append(point_body)

            # 3. categorize points by zone and find the closest point for each zoned region
            if abs(point_heading_deg) > self.obstacle_announce_range_from_center_far_deg:
                # add point to unzoned region
                far_unzoned.append(zoneElement)
            else:
                # add point to zone
                zone_index = (point_heading_deg + zone_origin_offset_from_center) // 30
                zone_index = int(min(max(0, zone_index), num_zones-1)) # bound for edge conditions and for end-zone expansion
                far_zones[zone_index].append(zoneElement)
                # update the closest point index for this zone
                if far_zones_closest_index[zone_index] is None or square_distance < far_zones[zone_index][far_zones_closest_index[zone_index]].square_distance:
                    far_zones_closest_index[zone_index] = len(far_zones[zone_index])-1

        # update histories to remove the cleared elements
        self.obstacles_near_announced_map = tmp_near_pts_map
        self.obstacles_far_announced_map = tmp_far_pts_map

        #
        # Process new obstacle points
        #

        num_obstacle_points = obstacles_map_2d.shape[0]
        new_near_zones = [None] * num_zones
        new_far_zones = [None] * num_zones

        # Compute body coordinates and square distances
        # first recenter on the body origin
        # then yaw to body heading keeping level with the horizon (i.e., no pitch/roll)
        obstacles_body_2d = np.matmul((obstacles_map_2d - bodyOrigin_map_2d), Rz_map_body) # left matrix multiplication for row-vector format
        obstacle_square_distances = np.sum(obstacles_body_2d**2, axis=1)

        # sort new obstacle points by square distance using min heap with tuple elements:
        #   0: square distance to point
        #   1: point map coordinate
        #   2: point body coordinate
        obstacles_min_heap = []
        for i in range(num_obstacle_points):
            obstacles_min_heap.append((obstacle_square_distances[i], obstacles_map_2d[i,:], obstacles_body_2d[i,:]))
        heapq.heapify(obstacles_min_heap)
        
        # process obstacle points in sorted order
        closest_obstacle_processed = False
        with self.reannounce_obstacles_lock:
            while len(obstacles_min_heap) > 0 and \
                    not (self.obstacle_announce_only_closest and closest_obstacle_processed): # if enabled, process only the first (closest point)

                # get point parameters
                obstacle_square_distance, obstacle_point_map, obstacle_point_body = heapq.heappop(obstacles_min_heap)
                obstacle_point_heading = self.heading_from_bodypoint2d(obstacle_point_body)

                if self.one_shot_debug: print(f"heading: {obstacle_point_heading}, body: {obstacle_point_body}, distance: {math.sqrt(obstacle_square_distance)*self.meters_to_ft}")

                # compute zone parameters
                obstacle_zone_index = (obstacle_point_heading + zone_origin_offset_from_center) // 30
                obstacle_zone_index = int(min(max(0, obstacle_zone_index), num_zones-1))

                # distance check
                # check that point is within range for announcement
                near_threshold_met = False
                far_threshold_met = False
                # near announcement
                if obstacle_square_distance <= announce_square_distance_near:

                    # skip points lieing outside the near announcement angle
                    if abs(obstacle_point_heading) > self.obstacle_announce_range_from_center_near_deg:
                        if not self.obstacle_limit_closest_to_announcement_range:
                            closest_obstacle_processed = True
                        continue
                    else:
                        closest_obstacle_processed = True

                    near_threshold_met = True

                    if self.one_shot_debug:
                        print(f"Near Announcement Threshold:")
                        print(f"  Zone {obstacle_zone_index}, map: {obstacle_point_map}, body: {obstacle_point_body}, distance: {math.sqrt(obstacle_square_distance)*self.meters_to_ft}, heading: {obstacle_point_heading}")

                    # check for closer obstacle at this zone index
                    # (near zones only)
                    # check new near announcments
                    if new_near_zones[obstacle_zone_index] is not None and obstacle_square_distance >= new_near_zones[obstacle_zone_index].square_distance:
                        continue    # a closer new obstacle exists

                    # check if a closer prior announcement exists
                    # unless a forced reannouncement has been requested
                    if not self.reannounce_obstacles:

                        # check previous near announcements in this zone
                        if len(near_zones[obstacle_zone_index]) != 0 and obstacle_square_distance >= near_zones[obstacle_zone_index][near_zones_closest_index[obstacle_zone_index]].square_distance:
                            continue    # a closer prior announcment exists

                        # for the globally closest obstacle setting, check if a closer prior
                        # announcement exists anywhere if not limiting to the announcement range
                        if self.obstacle_announce_only_closest and not self.obstacle_limit_closest_to_announcement_range:
                            for zone_idx in range(num_zones):
                                if len(near_zones[zone_idx]) > 0 and obstacle_square_distance >= near_zones[zone_idx][near_zones_closest_index[zone_idx]].square_distance:
                                    continue    # a closer global announcement exists
                            for zone_element in near_unzoned:
                                if obstacle_square_distance >= zone_element.square_distance:
                                    continue    # a closer global announcement exists

                # far announcement
                elif self.announce_far_obstacles and obstacle_square_distance <= announce_square_distance_far:

                    # skip points lieing outside the far announcement angle
                    if abs(obstacle_point_heading) > self.obstacle_announce_range_from_center_far_deg:
                        if not self.obstacle_limit_closest_to_announcement_range:
                            closest_obstacle_processed = True
                        continue
                    else:
                        closest_obstacle_processed = True

                    #print(f"far_threshold_met:  obstacle_square_distance {obstacle_square_distance} <= announce_square_distance_far {announce_square_distance_far}")
                    far_threshold_met = True

                    if self.one_shot_debug:
                        print(f"Far Announcement Threshold:")
                        print(f"  Zone {obstacle_zone_index}, map: {obstacle_point_map}, body: {obstacle_point_body}, distance: {math.sqrt(obstacle_square_distance)*self.meters_to_ft}, heading: {obstacle_point_heading}")

                    # check for closer point at this zone index
                    # (near and far zones)
                    #  Note: any point existing in a new near zone is closer than a far point by definition
                    if new_near_zones[obstacle_zone_index] is not None or \
                            (new_far_zones[obstacle_zone_index] is not None and obstacle_square_distance >= new_far_zones[obstacle_zone_index].square_distance):
                        continue    # a closer new obstacle exists

                    if not self.reannounce_obstacles:

                        # Note: points existing in a previously announced near zone might not be closer than a
                        #       far point because near points are not cleared until they reach the clearing distance
                        #       which may be farther away than the near announcment threshold distance
                        if (len(near_zones[obstacle_zone_index]) > 0 and obstacle_square_distance >= near_zones[obstacle_zone_index][near_zones_closest_index[obstacle_zone_index]].square_distance) or \
                                (len(far_zones[obstacle_zone_index]) != 0 and obstacle_square_distance >= far_zones[obstacle_zone_index][far_zones_closest_index[obstacle_zone_index]].square_distance):
                            continue    # a closer prior announcment exists

                        # for the globally closest obstacle setting,
                        # potentially check if a closer prior announcement exists anywhere
                        if self.obstacle_announce_only_closest and not self.obstacle_limit_closest_to_announcement_range:
                            for zone_idx in range(num_zones):
                                if (len(near_zones[zone_idx]) > 0 and obstacle_square_distance >= near_zones[zone_idx][near_zones_closest_index[zone_idx]].square_distance) or \
                                        (len(far_zones[zone_idx]) > 0 and obstacle_square_distance >= far_zones[zone_idx][far_zones_closest_index[zone_idx]].square_distance):
                                    continue    # a closer global announcement exists
                            for zone_element in far_unzoned:
                                if obstacle_square_distance >= zone_element.square_distance:
                                    continue    # a closer global announcement exists
                else:
                    # point is out-of-range
                    continue

                # clearance check
                # check that point has sufficient clearance from previous announcements
                clearance_met = True

                # near zone check applies to both near and far points
                if near_threshold_met or far_threshold_met:
                    # consolidate near zone announcements into one list
                    clearance_zone_elements = []
                    for zidx in range(num_zones):
                        # prior announced zoned points
                        if not self.reannounce_obstacles:
                            clearance_zone_elements += near_zones[zidx]
                        # newly queued announcements
                        if new_near_zones[zidx] is not None:
                            clearance_zone_elements.append(new_near_zones[zidx])
                    # prior announced unzoned points
                    if not self.reannounce_obstacles:
                        clearance_zone_elements += near_unzoned

                    # check consolidated list
                    for zone_element in clearance_zone_elements:
                        # clearance distance
                        square_clearance = np.sum((obstacle_point_body - zone_element.point_body)**2)
                        if square_clearance < clearance_square_distance_near:
                            clearance_met = False
                            break
                        # clearance angle from closer points
                        if zone_element.square_distance < obstacle_square_distance and \
                                abs(obstacle_point_heading - zone_element.point_heading) < self.obstacle_clearance_angle_deg:
                            clearance_met = False
                            break

                # far zone check applies only to far points
                if clearance_met and far_threshold_met:
                    # consolidate far zone announcements into one list
                    clearance_zone_elements = []
                    for zidx in range(num_zones):
                        # prior announced zoned points
                        if not self.reannounce_obstacles:
                            clearance_zone_elements += far_zones[zidx]
                        # newly queued announcements
                        if new_far_zones[zidx] is not None:
                            clearance_zone_elements.append(new_far_zones[zidx])
                    # prior announced unzoned points
                    if not self.reannounce_obstacles:
                        clearance_zone_elements += far_unzoned

                    # check consolidated list
                    for zone_element in clearance_zone_elements:
                        # clearance distance
                        square_clearance = np.sum((obstacle_point_body - zone_element.point_body)**2)
                        if square_clearance < clearance_square_distance_far:
                            clearance_met = False
                            break
                        # clearance angle from closer points
                        if zone_element.square_distance < obstacle_square_distance and \
                                abs(obstacle_point_heading - zone_element.point_heading) < self.obstacle_clearance_angle_deg:
                            clearance_met = False
                            break

                # queue point for new announcement
                if clearance_met:
                    if near_threshold_met:
                        new_near_zones[obstacle_zone_index] = ZoneElement(obstacle_point_body, obstacle_square_distance, obstacle_point_heading, obstacle_point_map)
                    elif far_threshold_met:
                        new_far_zones[obstacle_zone_index] = ZoneElement(obstacle_point_body, obstacle_square_distance, obstacle_point_heading, obstacle_point_map)
                    if self.one_shot_debug: print("  queue announcement")
                else:
                    if self.one_shot_debug: print("  clearance not met")
                    continue

        # announce the newly queued zones
        # far_points_changed = False
        # near_points_changed = False
        new_announcements = []
        for zoneElement in new_near_zones:
            if zoneElement is not None:
                # add new announcment
                new_announcements.append(zoneElement)
                # append to announcement history
                self.obstacles_near_announced_map.append(zoneElement.point_map)
                #near_points_changed = True
                #rospy.logwarn(f"near announcement: map {zoneElement.point_map}, body {zoneElement.point_body}, distance: {math.sqrt(zoneElement.square_distance)*self.meters_to_ft} at {zoneElement.point_heading}")
        for zoneElement in new_far_zones:
            if zoneElement is not None:
                new_announcements.append(zoneElement)
                self.obstacles_far_announced_map.append(zoneElement.point_map)
                #far_points_changed = True
                #rospy.logwarn(f"far announcement: map_point {zoneElement.point_map}, body {zoneElement.point_body}, distance: {math.sqrt(zoneElement.square_distance)*self.meters_to_ft} at {zoneElement.point_heading}")
        # announce all new obstacles
        if len(new_announcements) > 0:
            self.announce_obstacles(new_announcements, bodyOrigin_map_2d)

        # # Debug
        # print(f"new_announcements: {len(new_announcements)}, near_announcements: {len(self.obstacles_near_announced_map)}, far_announcements: {len(self.obstacles_far_announced_map)}")
        # if near_points_changed or far_points_changed:
        #     print("\n")
        #     rospy.logwarn("All Near Announcements:")
        #     for i, pt in enumerate(self.obstacles_near_announced_map):
        #         rospy.logwarn(f" {i}  map: {pt}")
        #     rospy.logwarn("All Near Pre-Zones:")
        #     for zone_index in range(0,num_zones):
        #         for element in near_zones[zone_index]:
        #             rospy.logwarn(f" Zone {zone_index}:  map: {element.point_map}, body: {element.point_body}, distance: {math.sqrt(element.square_distance)*self.meters_to_ft}, heading: {element.point_heading}")
        #     for element in near_unzoned:
        #         rospy.logwarn(f" Un-Zoned:  map: {element.point_map}, body: {element.point_body}, distance: {math.sqrt(element.square_distance)*self.meters_to_ft}, heading: {element.point_heading}")
        #     rospy.logwarn("All Near New-Zones:")
        #     for zone_index in range(0,num_zones):
        #         if new_near_zones[zone_index] is not None:
        #             element = new_near_zones[zone_index]
        #             rospy.logwarn(f" Zone {zone_index}:  map: {element.point_map}, body: {element.point_body}, distance: {math.sqrt(element.square_distance)*self.meters_to_ft}, heading: {element.point_heading}")
        #     print("-------------------------")
        #     rospy.logwarn("All Far Announcements:")
        #     for i, pt in enumerate(self.obstacles_far_announced_map):
        #         rospy.logwarn(f" {i}  map: {pt}")
        #     rospy.logwarn("All Far Pre-Zones:")
        #     for zone_index in range(0,num_zones):
        #         for element in far_zones[zone_index]:
        #             rospy.logwarn(f" Zone {zone_index}:  map: {element.point_map}, body: {element.point_body}, distance: {math.sqrt(element.square_distance)*self.meters_to_ft}, heading: {element.point_heading}")
        #     for element in far_unzoned:
        #         rospy.logwarn(f" Un-Zoned:  map: {element.point_map}, body: {element.point_body}, distance: {math.sqrt(element.square_distance)*self.meters_to_ft}, heading: {element.point_heading}")
        #     rospy.logwarn("All Far New-Zones:")
        #     for zone_index in range(0,num_zones):
        #         if new_far_zones[zone_index] is not None:
        #             element = new_far_zones[zone_index]
        #             rospy.logwarn(f" Zone {zone_index}:  map: {element.point_map}, body: {element.point_body}, distance: {math.sqrt(element.square_distance)*self.meters_to_ft}, heading: {element.point_heading}")
        #     print("\n")


        if publish_obstacle_map:

            # Build local obstacle image for display on GUI
            #
            # build a 2D image for a top-down view of local obstacles
            # center this image on the body frame and orient the forward body direction
            # upwards in the image
            #
            #   image coordinates follow convention:
            #     img_x = right in img
            #     img_y = down in img
            #
            #   we want the body frame axes to align with the image axes as follows:
            #     body_x -> up in img    (-img_y)
            #     body_y -> left in img  (-img_x)

            # transform to metric image coordinates
            points_img_2d = np.empty(obstacles_body_2d.shape)
            points_img_2d[:,0] = -obstacles_body_2d[:,1]
            points_img_2d[:,1] = -obstacles_body_2d[:,0]
            # convert from metric image to pixel coordinates
            img_center = np.array([grid_width/2, grid_height/2])
            points_pixel = np.round((points_img_2d * grid_resolution_per_meter) + img_center).astype(np.int32)  # shift the body origin to the image center
            # clip to image bounds
            valid_x = np.logical_and(points_pixel[:,0] >= 0, points_pixel[:,0] < grid_width)
            valid_y = np.logical_and(points_pixel[:,1] >= 0, points_pixel[:,1] < grid_height)
            valid_pts = np.logical_and(valid_x, valid_y)
            points_pixel_valid = points_pixel[valid_pts,:]

            # build image
            obstacleImg = np.zeros((grid_height, grid_width, 3), np.uint8)
            # white:  obstacles 
            obstacleImg[points_pixel_valid[:,1], points_pixel_valid[:,0], :] = 255
            # gray:  user position
            #   if grid has an even number of rows & columns then mark the 4 pixels surrounding the grid center
            #   otherwise mark the one center pixel
            center_row = grid_height//2
            center_col = grid_width//2
            if grid_height % 2 == 0 and grid_width % 2 == 0:
                obstacleImg[center_row:center_row+1,center_col:center_col+1,:] = np.array([150,150,150])
            else:
                obstacleImg[center_row,center_col,:] = np.array([150,150,150])
            # green:  far announcements 
            for i, point_map in enumerate(self.obstacles_far_announced_map):
                point_body = np.matmul((point_map - bodyOrigin_map_2d), Rz_map_body) # use left matrix multiplication for row-vector format
                point_img = np.array([-point_body[1], -point_body[0]])
                point_pixel = np.round((point_img * grid_resolution_per_meter) + img_center).astype(np.int32)  # shift the body origin to the image center
                if point_pixel[0] >= 0 and point_pixel[0] < grid_width and point_pixel[1] >= 0 and point_pixel[1] < grid_height:
                    obstacleImg[point_pixel[1], point_pixel[0], :] = np.array([0, 255, 0])

                # # Debug
                # # ---------   
                #     if near_points_changed or far_points_changed:
                #         rospy.logerr(f"plotting far pixel [{point_pixel[1]},{point_pixel[0]}]  map: {point_map}, body: {point_body}, img: {point_img}, pixel: {point_pixel}")
                # else:
                #     rospy.logerr(f"obstacleImg point ({point_pixel[0]},{point_pixel[1]}) is out of bounds")
                # # ---------
            # red:  near announcements 
            for i, point_map in enumerate(self.obstacles_near_announced_map):
                point_body = np.matmul((point_map - bodyOrigin_map_2d), Rz_map_body) # use left matrix multiplication for row-vector format
                point_img = np.array([-point_body[1], -point_body[0]])
                point_pixel = np.round((point_img * grid_resolution_per_meter) + img_center).astype(np.int32)  # shift the body origin to the image center
                if point_pixel[0] >= 0 and point_pixel[0] < grid_width and point_pixel[1] >= 0 and point_pixel[1] < grid_height:
                    obstacleImg[point_pixel[1], point_pixel[0], :] = np.array([255, 0, 0])
                    
                # # Debug
                # # ---------
                #     if near_points_changed or far_points_changed:
                #         rospy.logerr(f"plotting near pixel [{point_pixel[1]},{point_pixel[0]}]  map: {point_map}, body: {point_body}, img: {point_img}, pixel: {point_pixel}")
                # else:
                #     rospy.logerr(f"obstacleImg point ({point_pixel[0]},{point_pixel[1]}) is out of bounds")
                # # ---------

            # publish local obstacle image
            self.publish_local_obstacle_map_image(obstacleImg)

        self.one_shot_debug = False
        self.clear_reannounce_obstacles()


    def process_landmarks(self, body_pos_map, landmarks):

        rospy.logerr("AudioFeedback::process_landmarks is deprecated and needs to be updated")
        
        # # only process if audio service is online
        # if not self.audio_service_is_online():
        #    return

        # if not landmarks or len(landmarks) == 0:
        #     return

        # if time.time() - self.landmark_last_process_time < self.landmark_speech_period:
        #     return
        # self.landmark_last_process_time = time.time()

        # sequential = False
        # positions = []
        # words = []
        # for landmark in landmarks:
            
        #     announce_dist = False
        #     if landmark.landmarkId not in self.object_text_map:
        #         continue

        #     location = np.array([
        #         landmark.landmarkPose_WorldCoords.translation.x,
        #         landmark.landmarkPose_WorldCoords.translation.y,
        #         landmark.landmarkPose_WorldCoords.translation.z
        #     ])

        #     distance = np.linalg.norm(location - body_pos_map)
        #     distance = 3.28084 * distance #feet conversion

            
        #     if landmark.landmarkId not in self.landmark_Id_to_distance_map.keys():
        #         self.landmark_Id_to_distance_map[landmark.landmarkId] = distance
            
        #     if distance < self.landmark_dist_threshold_ft:
        #         announce_dist = True

        #     saved_distance = self.landmark_Id_to_distance_map[landmark.landmarkId]

        #     if abs(saved_distance - distance) > saved_distance * self.landmark_announce_percent_change:
        #         if distance <= self.landmark_secondary_dist_threshold_ft:
        #             announce_dist = True
                
        #         self.landmark_Id_to_distance_map[landmark.landmarkId] = distance
            
            
        #     text = self.object_text_map[landmark.landmarkId]
            
        #     if announce_dist:
        #         text = text + f" {round(distance)} feet"
        #         positions.append(location)
        #         words.append(text)

        # if len(words) > 0:

        #     positions = np.array(positions).flatten()
        #     audio_msg = PlayAudio()
        #     self.landmark_announce_count += 1
        #     audio_msg.seq_id = self.landmark_announce_count
        #     audio_msg.use_spatial_sound = True
        #     audio_msg.sequential = sequential
        #     audio_msg.words = words
        #     audio_msg.positions = positions
        #     self.play_audio_msg(audio_msg)

        #     # state = al.ALint(0)
        #     # if len(sources) == 0:
        #     #     return
        #     # self.update_source_state(sources[0], state)
        #     # while(state.value == al.AL_PLAYING):
        #     #     self.update_source_state(sources[0], state)
        #     #     time.sleep(0.01)


    def publish_local_obstacle_map_image(self, img, stamp=None):
        """
        Publish debug image if any subscribers exist
        """
        if self.pub_local_obstacle_map_image.get_num_connections() > 0:
            self.pub_local_obstacle_map_image_count += 1

            # for CompressedImage message
            #
            # NOTE: use PNG compression rather than JPEG here because
            #       JPEG compression almost entirely blurs away distinct single-pixel colors
            #       whereas PNG compression maintians single-pixel color differences
            #
            msg = CompressedImage()
            msg.format = "png"
            msg.data = cv2.imencode(".png", img)[1].tobytes()
            # msg.format = "jpeg"
            # msg.data = cv2.imencode(".jpg", img)[1].tobytes()

            # for Non-Compressed Image message
            #msg = self.cv_bridge.cv2_to_imgmsg(img, encoding="passthrough")
            
            msg.header.seq = self.pub_local_obstacle_map_image_count
            if stamp:
                msg.header.stamp = stamp
            self.pub_local_obstacle_map_image.publish(msg)


    def heading_from_bodypoint2d(self, point_2d):
        """
        Returns the relative body heading (in degrees) towards a point given in 2D body coordinates
        where heading 0 degrees corresponds with the body x-axis (forward) and -90 degrees corresponds
        with the body y-axis (left)

        points_2d      numpy array (2 x 1), 2D point in body coordinates
        return         [-180.0, 180.0] deg
        """

        #rospy.logerr(f"heading_from_bodypoint2d: point_2d {point_2d}")

        return -(math.atan2(point_2d[1], point_2d[0]) * 180 / math.pi)


    def get_path_length(self, path):
        path_length = 0.0
        for i in range(1, path.shape[1]):
            path_length += np.linalg.norm(path[0:3, i] - path[0:3, i - 1])
        return path_length


    def announce_obstacles(self, zone_elements: List[ZoneElement], bodyOrigin_map_2d):
        """
        zone_elements   list of ZoneElement objects to be announced
        """

        if len(zone_elements) == 0:
            return
        
        phrases = []

        # obstacle alert
        if self.obstacle_alert_type is not None:
            phrase = AudioPhrase()
            segment = AudioPhraseSegment()
            if len(zone_elements) == 1:
                segment.element = self.obstacle_alert_sound_singular
            else:
                segment.element = self.obstacle_alert_sound_plural
            segment.element_type = self.obstacle_alert_type
            segment.volume_adjust_db = self.obstacle_alert_volume_adjust_db
            segment.clip_end_seconds = self.obstacle_alert_clip_end_seconds
            phrase.segments = [segment]
            phrase.position = [bodyOrigin_map_2d[0], bodyOrigin_map_2d[1], 0]
            phrases.append(phrase)

        # obstacle description
        for i, zone_element in enumerate(zone_elements):

            # adjust the heading by -15 degrees (for the start of the 12 o'clock zone)
            # and divide by the 30 degree zone width to find the o'clock position
            oclock_angle = int(round(zone_element.point_heading - (-15))) // 30
            if oclock_angle < 0 or oclock_angle > 12:
                oclock_angle = oclock_angle % 12
            if oclock_angle == 0:
                oclock_angle = 12

            distance_ft = int(round(math.sqrt(zone_element.square_distance) * self.meters_to_ft))

            parts = []
            # add "and" with last obstacle if more than one obstacle is being announced
            if len(zone_elements) > 1 and i == len(zone_elements)-1:
                parts.append("and")
            if distance_ft < 2:
                parts.append(f"{oclock_angle} o'clock")
            else:
                # include obstacle distance if 2 feet away or more
                if self.split_generated_text:
                    # split text into parts for each obstacle
                    parts.append(f"{oclock_angle} o'clock", f"at {distance_ft} feet")
                else:
                    # keep text together for each obstacle
                    # (split text for different obstacles)    
                    parts.append(f"{oclock_angle} o'clock at {distance_ft} feet")
            
            segments = []
            for text in parts:
                segment = AudioPhraseSegment()
                segment.element = text
                segment.element_type = 'text'
                segment.clip_end_seconds = self.split_text_clip_end_seconds
                segments.append(segment)

            phrase = AudioPhrase()
            phrase.segments = segments
            phrase.position = zone_element.point_map
            phrases.append(phrase)

        audio_msg = PlayAudio()
        audio_msg.use_spatial_sound = True
        audio_msg.seq_id = 0
        audio_msg.sequential = True
        audio_msg.phrases = phrases
        self.play_audio_msg(audio_msg)


    def announce_path_length(self, path_length_ft, path_position_m, announce_path_greater_than):

        segment = AudioPhraseSegment()
        if announce_path_greater_than:
            segment.element = f"Destination more than {round(path_length_ft)} feet"
        else:
            segment.element = f"Destination {round(path_length_ft)} feet"
        segment.element_type = 'text'

        phrase = AudioPhrase()
        phrase.segments = [segment]
        phrase.position = path_position_m

        audio_msg = PlayAudio()
        audio_msg.use_spatial_sound = True
        audio_msg.seq_id = 0
        audio_msg.sequential = False
        audio_msg.phrases = [phrase]
        self.play_audio_msg(audio_msg)


    def announce_path(self, path, body_position_map):
        
        path_pos = path[:3,1]
        dir_towards_path_2d = path_pos[:2] - body_position_map[:2]

        next_node_distance = np.linalg.norm(dir_towards_path_2d)
        ang_oclock = int(-1 * ((math.atan2(dir_towards_path_2d[1], dir_towards_path_2d[0]) * (180/np.pi) + 15) // 30) % 12)
        if ang_oclock == 0:
            ang_oclock = 12

        segment = AudioPhraseSegment()
        segment.element = f"Path {ang_oclock} o'clock {round(next_node_distance * self.meters_to_ft)} feet"
        segment.element_type = 'text'
            
        phrase = AudioPhrase()
        phrase.segments=[segment]
        phrase.position = path_pos

        audio_msg = PlayAudio()
        audio_msg.use_spatial_sound = True
        audio_msg.seq_id = 0
        audio_msg.sequential = False
        audio_msg.phrases = [phrase]
        self.play_audio_msg(audio_msg)


    def announce_point(self, point: np.ndarray, t_map2body: np.ndarray, body_look_dir: np.ndarray):
        point_offset = point - t_map2body

        point_offset[2] = 0
        body_look_dir[2] = 0

        point_offset = point_offset/np.linalg.norm(point_offset)
        body_look_dir = body_look_dir/np.linalg.norm(body_look_dir)

        theta = np.degrees(np.arccos(np.dot(point_offset, body_look_dir)))
        cross = np.cross(point_offset, body_look_dir)

        if cross[2] < 0:
            theta = -theta

        oclock_angle = round((12 - (theta/(30))) % 12)
        if oclock_angle == 0:
            oclock_angle = 12

        segment = AudioPhraseSegment()
        segment.element = f"Object at {oclock_angle} o'clock"
        segment.element_type = 'text'

        phrase = AudioPhrase()
        phrase.segments = [segment]
        phrase.position = point

        audio_msg = PlayAudio()
        audio_msg.use_spatial_sound = True
        audio_msg.seq_id = 0
        audio_msg.sequential = False
        audio_msg.phrases = [phrase]
        self.play_audio_msg(audio_msg)
        

    def play_goal_audio(self, body_pos_map):

        segment = AudioPhraseSegment()
        segment.element = "goal reached!"
        segment.element_type = 'text'

        phrase = AudioPhrase()
        phrase.segments = [segment]
        phrase.position = body_pos_map

        audio_msg = PlayAudio()
        audio_msg.use_spatial_sound = True
        audio_msg.seq_id = 0
        audio_msg.sequential = False
        audio_msg.phrases = [phrase]
        self.play_audio_msg(audio_msg)

    
    def play_audio_msg(self, msg: PlayAudio, blocking: bool=True):

        # wait for prior messages to finish
        # (in case of multithreaded calls)
        with self.audio_playing_lock:
            self.playing = True

        # send audio message
        if blocking:

            # send audio using ROS service
            # (blocks until response received)
            try:
                response = self.play_audio_query(PlayAudioSrvRequest(msg=msg))
            except rospy.ServiceException as e:
                rospy.logerr("PlayAudioSrv service call failed: %s"%e)
                with self.audio_playing_lock:
                    self.playing = False
                return
        else:
            # send audio using ROS message
            # (non-blocking)
            self.pub_play_audio.publish(msg)
            
        with self.audio_playing_lock:
            self.playing = False


    def audio_service_is_online(self):
        """
        Returns true if audio service is online
        otherwise displays a warning at a periodic rate and returns false
        """

        try:
            rospy.wait_for_service(self.play_audio_srv_topic, timeout=0.01)
            return True
        except rospy.ROSException as e:
            if self.last_audio_service_offline_warning is None or self.last_audio_service_offline_warning > rospy.get_time() + 4.0:
                rospy.logwarn(f"Audio service {self.play_audio_srv_topic} is offline")
                self.last_audio_service_offline_warning  = rospy.get_time()
            return False
