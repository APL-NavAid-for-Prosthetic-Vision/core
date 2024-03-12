"""
  Copyright 2024 The Johns Hopkins University /
  Applied Physics Laboratory LLC. All Rights Reserved.

  This is written for >= python 3.8

"""


from enum import Enum

import datetime
import os
import pathlib

import rosbag


class RosbagState(Enum):
    IDLE = 0
    RECORDING = 1


class RosbagRecorder:
    """

    """

    
    def __init__(self, configs):
        
        
        self.state = RosbagState.IDLE

        ## base file names
        self.file_name = configs["file_name_output"]
        self.config_file_name = configs["config_file_name"]


        self.project_root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
        # this is relative to the root dir of core
        self.config_files_dir = os.path.join(self.project_root_dir, configs["config_files_dir"])

        # user workspace dir
        self.user_home_dir = pathlib.Path.home()
        self.output_bags_dir = os.path.join(self.user_home_dir, configs["output_dir"])

        print(f" self.output_bags_dir= {self.output_bags_dir} ")

        # check if output folder needs to be created
        if not os.path.isdir(self.output_bags_dir):
            os.makedirs(self.output_bags_dir)

    
    def start(self, file_name:str="", config_file_name:str=""):
        """ start function
        if possible starts the rosbag recording.

        params:
        file_name= string with name of the rosbag to save (defult="" set the base file name)
        config_file_name= string with the config file to use for rosbag if different from original (defult="" set the base file name)

        Returns:
        state= int with the state of response; 0 -> successful, -1 -> state in RECORDING, -2 -> incorrect config file name or not found 
        """

        if self.state is RosbagState.RECORDING:
            return -1
        
        # check the file name and config file are valid
        if file_name is not "":
            self.file_name = file_name

        if config_file_name is not "":
            self.config_file_name = config_file_name
        
        # check the config_file_name is available in the folder
        ## todo


        # append timestamp to name
        # this is the output file
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M")
        self.file_name = f"{self.file_name}_{timestamp}.rosbag"

        ## SUB-FUNC to start recording
        print(f" ===> start RECORDING ... {self.file_name}")

        ## ---
        self.state = RosbagState.RECORDING

        
        return 0
    

    
    def stop(self):
        """ 

        """

        if self.state is RosbagState.IDLE:
            return -1
        

        # update state
        self.state = RosbagState.IDLE

        return 0