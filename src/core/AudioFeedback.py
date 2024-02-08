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

        self.object_distance_saved_map = {}
        self.cv_bridge = CvBridge()

        #self.landmark_sources_map = self.create_sources_map(self.object_text_map)

        # Application state
        self.curr_time = time.time()
        self.landmarks = []

        self.points_lock = Lock()
        self.position_lock = Lock()
        self.position = np.zeros((3,1), dtype=np.float32)

        # ROS publishers
        self.pubFeedbackAudio3D = rospy.Publisher("/feedback/audio3d", Audio3D, queue_size=1)
        self.pubAudioSource = rospy.Publisher("/feedback/audioSource", AudioSource, queue_size=1)
        self.pubAudioListener = rospy.Publisher("/feedback/audioListener", AudioListener, queue_size=1)
        self.pubPlayAudio = rospy.Publisher("/feedback/playAudio", PlayAudio, queue_size=1)

        #rospy.Subscriber("/rtabmap/obstacle_data", ObstacleMapData, self.obstacle_data_callback, queue_size=1, buff_size=20*1024*1024)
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


    # def process_local_obstacles(self, component_map: dict, T_map2body: np.ndarray):
    #     if len(self.old_queue) == 0:
    #         queue = []
    #         for label, point in component_map.items():
    #             queue.append((np.linalg.norm(T_map2body[:3, 3] - point),point))
    #         heapq.heapify(queue)
    #         self.old_queue = queue
    #         self.old_queue = self.new_queue
    def process_local_obstacles(self, component_list: list, t_map2body: np.ndarray, body_look_dir_map) -> None:
        
        new_component_tuples = []
        #print(component_list)
        for component_list_point, component_tuple in zip_longest(component_list, self.component_tuples):
            if component_list_point is None:
                break
            elif component_tuple is None:
                #announce
                new_component_tuples.append((np.linalg.norm(component_list_point - t_map2body), component_list_point))
            else:
            
                current_distance = np.linalg.norm(component_list_point - t_map2body)
                if current_distance <= component_tuple[0] * self.distance_drop_threshold:
                    ##announce
                    self.announce_point(component_list_point, t_map2body, body_look_dir_map)
                    new_component_tuple = (current_distance, component_list_point)
                elif current_distance >= component_tuple[0] * self.distance_raise_threshold:
                    ##announce
                    self.announce_point(component_list_point, t_map2body, body_look_dir_map)
                    new_component_tuple = (current_distance, component_list_point)
                else:
                    new_component_tuple = component_tuple
                
                new_component_tuples.append(new_component_tuple)
        
        self.component_tuples = new_component_tuples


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
