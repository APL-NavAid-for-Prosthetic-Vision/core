#!/usr/bin/env python

# Python Imports
from enum import Enum
from openal import audio, al, loaders

import rospy
import time
import math
from typing import List, Tuple
from threading import Lock

import numpy as np
from cv_bridge import CvBridge
from core.msg import Audio3D, AudioListener, AudioSource, PlayAudio
from rtabmap_ros.srv import *
from geometry_msgs.msg import Point
from sensor_msgs.msg import PointCloud
from rtabmap_ros.msg import ObstacleMapData, ObstaclesBBXMapData, ObstaclesLocalMap
from tf import transformations
import cv2
from itertools import zip_longest

import heapq

class AudioMode(Enum):
    OBSTACLE = 1
    LANDMARK = 2

class AudioFeedback:
    """
    The class contains state information and processing routines used
    by CoreNode for audio feedback.
    """    
    
    class ZoneElement:
        def __init__(self, point_body=None, square_distance=None, point_heading=None, point_map=None):
            self.point_map = point_map
            self.point_body = point_body
            self.square_distance = square_distance
            self.point_heading = point_heading


    def __init__(self):
        #create a mapping of landmark id to objects
        #create a list of landmarks within a threshold
        #have the ability for user to query location/announcements of all objects
        #update the sound position while its talking
        #try https://docs.panda3d.org/1.10/python/programming/audio/3d-audio

        # Application parameters
        self.mode = AudioMode.LANDMARK
        self.enable_feedback = True
        self.feedback_update_rate = 6
        self.dist_threshold = 5.0 #in feet
        self.secondary_dist_threshold = 20.0 #in feet
        self.speech_period = 3.0
        self.speech_segment_length_period = 7.0 #every n seconds, announce segment length if we're path planning
        self.old_queue = []
        self.new_queue = []
        self.announce_percent_change = 0.4 #how much percentage change to announce distance
        self.audio_cnt = 0
        self.current_points = []

        #component announcement parameters
        self.component_tuples = []
        self.distance_drop_threshold = 0.5
        self.distance_raise_threshold = 1.25
        #mapping of landmarkID to object wav file
        self.object_text_map = {
            5 : "chair",
            13 : "monitor",
            10 : "table",
            2 : "laptop",
            12 : "bed", 
            9 : "pillow",
            3 : "piano"
        }

        self.announcement_range_from_center_deg = 45
        self.announce_distance_near_ft = 2
        self.announce_distance_far_ft = 6
        self.announce_clearance_near_ft = 2
        self.announce_clearance_far_ft = 3
        self.clear_distance_near_ft = 4
        self.clear_distance_far_ft = 8
        self.near_points_announced_map = []
        self.far_points_announced_map = []

        self.object_distance_saved_map = {}
        self.cv_bridge = CvBridge()

        #self.landmark_sources_map = self.create_sources_map(self.object_text_map)

        # Application state
        self.curr_time = time.time()
        self.landmarks = []

        self.points_lock = Lock()
        self.position_lock = Lock()

        # ROS publishers
        self.pubFeedbackAudio3D = rospy.Publisher("/feedback/audio3d", Audio3D, queue_size=1)
        self.pubAudioSource = rospy.Publisher("/feedback/audioSource", AudioSource, queue_size=1)
        self.pubAudioListener = rospy.Publisher("/feedback/audioListener", AudioListener, queue_size=1)
        self.pubPlayAudio = rospy.Publisher("/feedback/playAudio", PlayAudio, queue_size=1)

        # rospy.Subscriber("/rtabmap/obstacle_data", ObstacleMapData, self.obstacle_data_callback, queue_size=1, buff_size=20*1024*1024)
        # rospy.Subscriber("/rtabmap/obstacles_map_feedback", ObstaclesBBXMapData, self.obstacle_data_callback2, queue_size=1)
        # rospy.Subscriber("/rtabmap/obstacles_local_map", PointCloud, self.obstacles_local_map_callback, queue_size=1)


    def play_goal_audio(self):
        play_goal_audio_msg = PlayAudio(False, 0, True, ["goal reached!"], self.position)
        self.pubPlayAudio.publish(play_goal_audio_msg)


    def process_landmarks(self, body_pos_map, body_look_dir_map, landmarks):
        
        listener_msg = AudioListener()

        self.position = np.copy(body_pos_map)
        
        orientation = [
            body_look_dir_map[0],
            body_look_dir_map[1],
            body_look_dir_map[2],
            0,0,1
        ]

        velocity = [0,0,0]

        listener_msg.position = self.position
        listener_msg.orientation = orientation
        listener_msg.velocity = velocity

        self.pubAudioListener.publish(listener_msg)

        if time.time() - self.curr_time < self.speech_period:
            return
        self.curr_time = time.time()

        sequential = False
        positions = []
        words = []
        for landmark in landmarks:
            
            announce_dist = False
            if landmark.landmarkId not in self.object_text_map:
                continue

            location = np.array([
                landmark.landmarkPose_WorldCoords.translation.x,
                landmark.landmarkPose_WorldCoords.translation.y,
                landmark.landmarkPose_WorldCoords.translation.z
            ])

            distance = np.linalg.norm(location - body_pos_map)
            distance = 3.28084 * distance #feet conversion

            
            if landmark.landmarkId not in self.object_distance_saved_map.keys():
                self.object_distance_saved_map[landmark.landmarkId] = distance
            
            if distance < self.dist_threshold:
                announce_dist = True

            saved_distance = self.object_distance_saved_map[landmark.landmarkId]

            if abs(saved_distance - distance) > saved_distance * self.announce_percent_change:
                if distance <= self.secondary_dist_threshold:
                    announce_dist = True
                
                self.object_distance_saved_map[landmark.landmarkId] = distance
            
            
            text = self.object_text_map[landmark.landmarkId]
            
            if announce_dist:
                text = text + f" {round(distance)} feet"
                positions.append(location)
                words.append(text)

        #print(self.object_distance_saved_map)
        positions = np.array(positions).flatten()
        play_audio_msg = PlayAudio()
        self.audio_cnt += 1
        play_audio_msg.seq_id = self.audio_cnt
        play_audio_msg.use_openal = True
        play_audio_msg.sequential = sequential
        play_audio_msg.words = words
        play_audio_msg.positions = positions
        self.pubPlayAudio.publish(play_audio_msg)

        # state = al.ALint(0)
        # if len(sources) == 0:
        #     return
        # self.update_source_state(sources[0], state)
        # while(state.value == al.AL_PLAYING):
        #     self.update_source_state(sources[0], state)
        #     time.sleep(0.01)


    def get_segment_length(self, path):
        total_seg_length = 0.0
        for i in range(1, path.shape[1]):
            total_seg_length += np.linalg.norm(path[0:3, i] - path[0:3, i - 1])
        return total_seg_length


    def announce_segment_length(self, segment_length, position):    
        words = []         
        words.append(f"Total distance remaining {round(3.28084 * segment_length)} feet")
        play_audio_msg = PlayAudio()
        play_audio_msg.use_openal = False
        play_audio_msg.seq_id = 0
        play_audio_msg.sequential = False
        play_audio_msg.words = words
        play_audio_msg.positions = position + np.array([1, 0, 0])
        self.pubPlayAudio.publish(play_audio_msg)


    def announce_path(self, path, position):
        dir_towards_path = path[:2, 1]
        next_node_distance = np.linalg.norm(dir_towards_path)
        ang_oclock = int(-1 * ((math.atan2(dir_towards_path[1], dir_towards_path[0]) * (180/np.pi)) // 30) % 12)
        if ang_oclock == 0:
            ang_oclock = 12
        words = []         
        words.append(f"{ang_oclock} o'clock. {round(3.28084 * next_node_distance)} feet")
        play_audio_msg = PlayAudio()
        play_audio_msg.use_openal = False
        play_audio_msg.seq_id = 0
        play_audio_msg.sequential = False
        play_audio_msg.words = words
        play_audio_msg.positions = position + np.array([1, 0, 0])
        self.pubPlayAudio.publish(play_audio_msg)


    def process_local_obstacle_map(self, obstacles_map_2d: np.ndarray, obstacles_body_2d: np.ndarray, bodyOrigin_map_2d: np.ndarray, Rz_map_body: np.ndarray) -> None:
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

        rospy.loginfo("process_local_obstacle_map()")

        # convert distance thresholds to meters
        ft_to_meters = 12 * 2.54 / 100
        announce_square_distance_near = (self.announce_distance_near_ft * ft_to_meters) ** 2
        announce_square_distance_far = (self.announce_distance_far_ft * ft_to_meters) ** 2
        announce_square_clearance_near = (self.announce_clearance_near_ft * ft_to_meters) ** 2
        announce_square_clearance_far = (self.announce_clearance_far_ft * ft_to_meters) ** 2
        clear_square_distance_near = (self.clear_distance_near_ft * ft_to_meters) ** 2
        clear_square_distance_far = (self.clear_distance_far_ft * ft_to_meters) ** 2

        # divide the local space into directional "o'clock" zones (30 deg zones)
        # to compute the number of zones on one side of center, subtract 15 deg 
        # to account for half of the central zone
        num_zones_each_side = (self.announcement_range_from_center_deg - 15) // 30
        partial_end_zone_width = (self.announcement_range_from_center_deg - 15) % 30
        if partial_end_zone_width > 5:
            # add additional end-zones if the announcement range extends at least
            # 5 degrees into partial ending zone regions
            num_zones_each_side = num_zones_each_side + 1
        # else: for partial end zones that have less than 5 degree overlap, these partial end-zone 
        #       regions are merged with the last complete zones at the boundaries, forming slightly
        #       oversized end-zones
        zone_origin_offset_from_center = num_zones_each_side * 30 + 15
        num_zones_total = num_zones_each_side * 2 + 1  # zones on each side + center zone


        #
        # Process previously announced obstacle points:
        #
        #  1. compute the local point parameters (body coordinate, heading, and distance)
        #  2. clear points from the announcment histories that have become too distant
        #  3. categorize the points by announcement zone, finding the closest point in each zone
        #
        # NOTE: iterate through the map points in reverse so that distant points can be removed 
        #       during iteration as needed (since if a point is removed while iterating forward
        #       then the point after it will be skipped in the next iteration)
        #

        # don't do this; it duplicates the same list object at all element positions
        #near_zones = [[]] * num_zones_total 
        #far_zones = [[]] * num_zones_total

        near_zones = [[] for i in range(num_zones_total)]
        far_zones = [[] for i in range(num_zones_total)]
        near_zones_closest_index = [None] * num_zones_total
        far_zones_closest_index = [None] * num_zones_total
        near_unzoned = []
        far_unzoned = []

        # near announcement history
        for i, point_map in enumerate(reversed(self.near_points_announced_map)):

            # 1. compute the local point parameters
            #    (body coordinate, heading, and distance to point)
            point_body = np.matmul((point_map - bodyOrigin_map_2d), Rz_map_body) # use left matrix multiplication for row-vector format
            #point_body = np.matmul(Rz_body_map, (point_map - bodyOrigin_map_2d))   # multiplication for column-vector format
            square_distance = np.sum(point_body**2)
            point_heading_deg = self.heading_to_bodypoint2d(point_body)
            zoneElement = self.ZoneElement(point_body, square_distance, point_heading_deg, point_map)

            # 2. clear distant points from announcement history
            if square_distance > clear_square_distance_near:
                # remove point from near announcement history
                del self.near_points_announced_map[-i-1] # correct the index for reversed iteration
                # transfer point to far announcment history to retain far memory of this announcement
                self.far_points_announced_map.append(point_map)
                rospy.logerr(f"clear near point {point_map}")
                continue

            # 3. categorize the point by announcement zone, keeping the closest point in each zone
            # points lieing outside all announcement zones
            if abs(point_heading_deg) > self.announcement_range_from_center_deg:
                near_unzoned.append(zoneElement)
            # compute the zone index
            zone_index = (point_heading_deg + zone_origin_offset_from_center) // 30
            # bound the zone index for edge conditions and for partial end-zone clipping
            zone_index = int(min(max(0, zone_index), num_zones_total-1))
            # add point to zone
            near_zones[zone_index].append(zoneElement)
            # update the closest point index for this zone
            if near_zones_closest_index[zone_index] is None or square_distance < near_zones[zone_index][near_zones_closest_index[zone_index]].square_distance:
                near_zones_closest_index[zone_index] = len(near_zones[zone_index])-1

        # far announcement history
        for i, point_map in enumerate(reversed(self.far_points_announced_map)):

            # 1. compute the local point parameters
            #    (body coordinate, heading, and distance to point)
            point_body = np.matmul((point_map - bodyOrigin_map_2d), Rz_map_body) # use left matrix multiplication for row-vector format
            #point_body = np.matmul(Rz_body_map, (point_map - bodyOrigin_map_2d))   # multiplication for column-vector format

            point_heading_deg = self.heading_to_bodypoint2d(point_body)
            square_distance = np.sum(point_body**2)
            zoneElement = self.ZoneElement(point_body, square_distance, point_heading_deg, point_map)

            # 2. clear distant points from announcment history
            if square_distance > clear_square_distance_far:
                del self.far_points_announced_map[-i-1] # correct the index for reversed iteration
                rospy.logerr(f"clear far point {point_map}")
                continue

            # 3. categorize the point by announcment zone, keeping the closest point in each zone
            # points lieing outside all announcement zones
            if abs(point_heading_deg) > self.announcement_range_from_center_deg:
                far_unzoned.append(zoneElement)
            # compute the zone index
            zone_index = (point_heading_deg + zone_origin_offset_from_center) // 30
            # bound the zone index for edge conditions and for partial end-zone clipping
            zone_index = int(min(max(0, zone_index), num_zones_total-1))
            # add point to zone
            far_zones[zone_index].append(zoneElement)
            # update the closest point index for this zone
            if far_zones_closest_index[zone_index] is None or square_distance < far_zones[zone_index][far_zones_closest_index[zone_index]].square_distance:
                far_zones_closest_index[zone_index] = len(far_zones[zone_index])-1


        #
        # Process new obstacle points
        #

        new_near_zones = [None] * num_zones_total
        new_far_zones = [None] * num_zones_total
        num_obstacle_points = obstacles_body_2d.shape[0]    # row-vector format
        # num_obstacle_points = obstacles_body_2d.shape[1]    # column-vector format
        for i in range(num_obstacle_points):

            # compute point parameters
            # row-vector format
            obstacle_point_map = obstacles_map_2d[i,:]
            obstacle_point_body = obstacles_body_2d[i,:]
            # # column-vector format
            # point_map = obstacles_map_2d[:,i].reshape((-1,1))  # reshape to column vector (i.e. 2D array with 1 column)
            # obstacle_point_body = obstacles_body_2d[:,i].reshape((-1,1))
            obstacle_square_distance = np.sum(obstacle_point_body**2)
            obstacle_point_heading = self.heading_to_bodypoint2d(obstacle_point_body)

            # compute zone parameters
            # skip points lieing outside all announcement zones
            if abs(obstacle_point_heading) > self.announcement_range_from_center_deg:
                continue
            obstacle_zone_index = (obstacle_point_heading + zone_origin_offset_from_center) // 30
            obstacle_zone_index = int(min(max(0, obstacle_zone_index), num_zones_total-1))

            # check near announcement threshold
            if obstacle_square_distance <= announce_square_distance_near:
                # process point further if it is the closest point in its zone
                if (len(near_zones[obstacle_zone_index]) == 0 or obstacle_square_distance < near_zones[obstacle_zone_index][near_zones_closest_index[obstacle_zone_index]].square_distance) and \
                   (new_near_zones[obstacle_zone_index] is None or obstacle_square_distance < new_near_zones[obstacle_zone_index].square_distance):

                    # check for required spatial clearance from previous announcements
                    clearance_met = True
                    # inspect the current zone and bordering zones
                    for zidx in range(max(0,obstacle_zone_index-1), min(num_zones_total,obstacle_zone_index+2)): # range should include obstacle_zone_index + 1
                        if len(near_zones[zidx]) > 0:
                            # as an approximation that should work sufficiently well,
                            # just check the nearest point in each zone
                            zone_point = near_zones[zidx][near_zones_closest_index[zidx]].point_body
                            square_clearance = np.sum((obstacle_point_body - zone_point)**2)
                            if square_clearance < announce_square_clearance_near:
                                clearance_met = False
                                break
                    # also inspect the non-zoned points if current zone is an end zone
                    if clearance_met and (obstacle_zone_index == 0 or obstacle_zone_index == num_zones_total-1):
                        for unzoned_element in near_unzoned:
                            square_clearance = np.sum((obstacle_point_body - unzoned_element.point_body)**2)
                            if square_clearance < announce_square_clearance_near:
                                clearance_met = False
                                break
                    if clearance_met:
                        # queue this point for announcment
                        new_near_zones[obstacle_zone_index] = self.ZoneElement(obstacle_point_body, obstacle_square_distance, obstacle_point_heading, obstacle_point_map)

            # check far announcement threshold
            elif obstacle_square_distance <= announce_square_distance_far:                
                # process point further if it is the closest point in its zone
                if (len(far_zones[obstacle_zone_index]) == 0 or obstacle_square_distance < far_zones[obstacle_zone_index][far_zones_closest_index[obstacle_zone_index]].square_distance) and \
                   (new_far_zones[obstacle_zone_index] is None or obstacle_square_distance < new_far_zones[obstacle_zone_index].square_distance):

                    # check for required spatial clearance from previous announcements
                    clearance_met = True
                    # inspect the current zone and bordering zones
                    for zidx in range(max(0,obstacle_zone_index-1), min(num_zones_total,obstacle_zone_index+2)): # range should include obstacle_zone_index + 1
                        if len(far_zones[zidx]) > 0:
                            # as an approximation that should work sufficiently well,
                            # just check the nearest point in each zone
                            zone_point = far_zones[zidx][far_zones_closest_index[zidx]].point_body
                            square_clearance = np.sum((obstacle_point_body - zone_point)**2)
                            if square_clearance < announce_square_clearance_far:
                                clearance_met = False
                                break
                    # also inspect the non-zoned points if current zone is an end zone
                    if clearance_met and (obstacle_zone_index == 0 or obstacle_zone_index == num_zones_total-1):
                        for unzoned_element in far_unzoned:
                            square_clearance = np.sum((obstacle_point_body - unzoned_element.point_body)**2)
                            if square_clearance < announce_square_clearance_far:
                                clearance_met = False
                                break
 
                    if clearance_met:
                        # queue this point for announcment
                        new_far_zones[obstacle_zone_index] = self.ZoneElement(obstacle_point_body, obstacle_square_distance, obstacle_point_heading, obstacle_point_map)

        # announce the newly queued zones and update announcement history
        far_points_changed = False
        near_points_changed = False
        for zoneElement in new_near_zones:
            if zoneElement is not None:
                self.announce_zoneElement(zoneElement)
                self.near_points_announced_map.append(zoneElement.point_map)
                rospy.logwarn(f"near announcement: map_point {zoneElement.point_map}")
                near_points_changed = True
        for zoneElement in new_far_zones:
            if zoneElement is not None:
                self.announce_zoneElement(zoneElement)
                self.far_points_announced_map.append(zoneElement.point_map)
                rospy.logwarn(f"far announcement: map_point {zoneElement.point_map}")
                far_points_changed = True

        # if near_points_changed:
        #     rospy.logwarn("\nAll Announced Near Points:")
        #     for i, pt in enumerate(self.near_points_announced_map):
        #         rospy.logwarn(f" {i} near_pt: {pt}")
        if far_points_changed:
            rospy.logwarn("\nAll Far Announcements:")
            for i, pt in enumerate(self.far_points_announced_map):
                rospy.logwarn(f" {i} far_pt: {pt}")

            rospy.logwarn("\nAll Far Pre-Zones:")
            for zone_index in range(0,num_zones_total):
                for i, element in enumerate(far_zones[zone_index]):
                    rospy.logwarn(f" Zone {zone_index}: {i}  map: {element.point_map}, body: {element.point_body}, square_dist: {element.square_distance}")
            for i, element in enumerate(far_unzoned):
                rospy.logwarn(f" Un-Zoned: {i}  map: {element.point_map}, body: {element.point_body}, square_dist: {element.square_distance}")

            rospy.logwarn("\nAll Far New-Zones:")
            for zone_index in range(0,num_zones_total):
                if new_far_zones[zone_index] is not None:
                    element = new_far_zones[zone_index]
                    rospy.logwarn(f" Zone {zone_index}: {0} map: {element.point_map}, body: {element.point_body}, square_dist: {element.square_distance}")


        # # sort obstacle points by square distance using min heap with tuple elements:
        # #   0: square distance to point
        # #   1: point coordinate
        # obstacle_min_heap = []
        # for i in range(obstacles_body_2d.shape[1]):
        #     obstacle_min_heap.append((np.sum(obstacles_body_2d[:,i]**2), obstacles_body_2d[:,i]))
        # heapq.heapify(obstacle_min_heap)
        # # process points in order of increasing distance
        # closest_point_by_region = [None] * num_zones_total
        # regions_not_visited = set([i for i in range(num_zones_total)])
        # while len(obstacle_min_heap) > 0:
        #     square_distance, point = heapq.heappop(obstacle_min_heap)


    def heading_to_bodypoint2d(self, point_2d):
        """
        Returns the heading (in degrees) towards a point represented in 2D body coordinates

        points_2d      numpy array (2 x 1), 2D point in body coordinates
        return         [-180.0, 180.0] deg
        """

        #rospy.logerr(f"heading_to_bodypoint2d: point_2d {point_2d}")

        return math.atan2(point_2d[0], point_2d[1]) * 180 / math.pi


    def announce_zoneElement(self, zoneElement: ZoneElement):
        
        # adjust the heading by -15 degrees (for the start of the 12 o'clock zone)
        # and divide by the 30 degree zone width to find the o'clock position
        oclock_angle = (zoneElement.point_heading - (-15)) // 30
        if oclock_angle <= 0 or oclock_angle > 12:
            oclock_angle = 12

        meters_to_ft = 100 / (12 * 2.54)
        distance_ft = math.sqrt(zoneElement.square_distance) * meters_to_ft

        words = []         
        words.append(f"Obstacle {distance_ft} feet at {oclock_angle} o'clock")
        play_audio_msg = PlayAudio()
        play_audio_msg.use_openal = False
        play_audio_msg.seq_id = 0
        play_audio_msg.sequential = False
        play_audio_msg.words = words
        play_audio_msg.positions = np.array([1, 0, 0])
        self.pubPlayAudio.publish(play_audio_msg)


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

        words = []         
        words.append(f"Object at {oclock_angle} o'clock")
        play_audio_msg = PlayAudio()
        play_audio_msg.use_openal = False
        play_audio_msg.seq_id = 0
        play_audio_msg.sequential = False
        play_audio_msg.words = words
        play_audio_msg.positions = np.array([1, 0, 0])
        self.pubPlayAudio.publish(play_audio_msg)


    # def process_local_obstacles(self, component_map: dict, T_map2body: np.ndarray):
    #     if len(self.old_queue) == 0:
    #         queue = []
    #         for label, point in component_map.items():
    #             queue.append((np.linalg.norm(T_map2body[:3, 3] - point),point))
    #         heapq.heapify(queue)
    #         self.old_queue = queue
    #         self.old_queue = self.new_queue

    # def process_local_obstacles(self, component_list: list, t_map2body: np.ndarray, body_look_dir_map) -> None:    
    #     new_component_tuples = []
    #     #print(component_list)
    #     for component_list_point, component_tuple in zip_longest(component_list, self.component_tuples):
    #         if component_list_point is None:
    #             break
    #         elif component_tuple is None:
    #             #announce
    #             new_component_tuples.append((np.linalg.norm(component_list_point - t_map2body), component_list_point))
    #         else:
    #             current_distance = np.linalg.norm(component_list_point - t_map2body)
    #             if current_distance <= component_tuple[0] * self.distance_drop_threshold:
    #                 ##announce
    #                 self.announce_point(component_list_point, t_map2body, body_look_dir_map)
    #                 new_component_tuple = (current_distance, component_list_point)
    #             elif current_distance >= component_tuple[0] * self.distance_raise_threshold:
    #                 ##announce
    #                 self.announce_point(component_list_point, t_map2body, body_look_dir_map)
    #                 new_component_tuple = (current_distance, component_list_point)
    #             else:
    #                 new_component_tuple = component_tuple
    #             new_component_tuples.append(new_component_tuple)
    #     self.component_tuples = new_component_tuples


    # def obstacle_data_callback(self, msg: ObstacleMapData):
    #     camPts = self.get_points_from_obstacle_data(msg)
    #     distances = []
    #     for cam_point in camPts:
    #         distances.append(np.linalg.norm([cam_point[0], cam_point[1], cam_point[2]]))
        

    # def segment_points_by_angle(points: List[List]):
    #     for camPt in points:
    #         angle = math.atan2(camPt[1], camPt[0]) * (180/np.pi)


    # def get_points_from_obstacle_data(self, msg: ObstacleMapData):
    #     """
    #     Compute an obstacle image using obstacle data from mapping (rather than
    #     using image processing of the current sensor frame) and publish the
    #     vision feedback image
    #     """
    #     #rospy.logwarn(f"\nsignatureId: {msg.signatureId}")
    #     #print(f" cameraModel (fx,fy,cx,cy,width,height): {self.fx} {self.fy} {self.cx} {self.cy} {self.caminfo.width} {self.caminfo.height}")
    #     q = msg.T_cam_pts.orientation
    #     T = transformations.quaternion_matrix(np.array([q.x, q.y, q.z, q.w]))
    #     R_cam_pts = T[0:3,0:3]
    #     p_cam_pts = np.array([msg.T_cam_pts.position.x, msg.T_cam_pts.position.y, msg.T_cam_pts.position.z])
    #     #print(" T_cam_pts:")
    #     #print(np.column_stack((T[0:3,:], p_cam_pts)))
    #     # parse data to extract 3D points
    #     #print(f" pts frame points:")
    #     dataImgs = []
    #     numTotalPoints = 0
    #     for data in msg.pointClouds:
    #         dataImg = self.cv_bridge.imgmsg_to_cv2(data, desired_encoding="passthrough")
    #         dataImgs.append(dataImg)
    #         if dataImg.shape[0] != 1:
    #             rospy.logerr("invalid obstacleData format")
    #         numTotalPoints += dataImg.shape[1]
    #     pts = np.empty([numTotalPoints, 3], dtype=np.float)
    #     pt_idx = 0
    #     for img_idx, dataImg in enumerate(dataImgs):
    #         # if pt_idx < 3:
    #         #     print(f" obstacleId: {msg.obstacleIds[img_idx]}")
    #         numPoints = dataImg.shape[1]
    #         for i in range(0,numPoints):
    #             pts[pt_idx,:] = dataImg[0,i,0:3]   # x,y,z (skip rgb)
    #             # if pt_idx < 3:
    #             #     print(f"  {pts[pt_idx,0]} {pts[pt_idx,1]} {pts[pt_idx,2]}")
    #             pt_idx += 1
    #     # transform points from pts frame to camera frame
    #     camPts = np.matmul(pts, R_cam_pts.T) + p_cam_pts
    #     return camPts



    # def obstacle_data_callback2(self, msg: ObstaclesBBXMapData):
    #     image = np.zeros((40, 40))
    #     max_distance = 2.5
    #     for occupancy_type_list in msg.occupancyTypesData:
    #         for j, obstacle in enumerate(occupancy_type_list.obstaclesData):
    #             # print(f"object {occupancy_type_list.obstaclesId[j]}\ncentroid: ({obstacle.center.x},{obstacle.center.y})")
    #             x_ratio = obstacle.center.x / max_distance
    #             y_ratio = obstacle.center.y / max_distance
    #             x = math.floor((image.shape[1]/2) + (x_ratio * image.shape[1]/2))
    #             y = math.floor((image.shape[0]/2) - (y_ratio * image.shape[0]/2))
    #             image[y, x] = 127
    #     cv2.namedWindow("image", cv2.WINDOW_KEEPRATIO)
    #     cv2.imshow("image", image)
    #     cv2.resizeWindow("image", 300, 300)
    #     cv2.waitKey(5)
