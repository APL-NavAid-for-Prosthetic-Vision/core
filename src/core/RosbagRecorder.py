"""
  Copyright 2024 The Johns Hopkins University /
  Applied Physics Laboratory LLC. All Rights Reserved.

  This is written for >= python 3.8

"""


from enum import Enum

import datetime
import os
import pathlib

import psutil
import subprocess
import signal

import yaml


class RosbagState(Enum):
    IDLE = 0
    RECORDING = 1


class RosbagRecorder:
    """ enables the ability to record rosbags
    this will record the list of topics specified in the config file  

    """

    
    def __init__(self, configs):
        
        self.state = RosbagState.IDLE

        ## base file names
        self.file_name = configs["file_name_output"]
        self.file_name_orig = self.file_name
        self.config_file_name = configs["config_file_name"]

        self.project_root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
        # this is relative to the root dir of core
        self.config_files_dir = os.path.join(self.project_root_dir, configs["config_files_dir"])

        # user workspace dir
        self.user_home_dir = pathlib.Path.home()
        self.output_bags_dir = os.path.join(self.user_home_dir, configs["output_dir"])

        # check if output folder needs to be created
        if not os.path.isdir(self.output_bags_dir):
            os.makedirs(self.output_bags_dir)

        ## 
        self.record_base_cmd = "rosbag record "
        self.process_pid = None

    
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
        if file_name != "":
            self.file_name = file_name

        if config_file_name != "":
            self.config_file_name = config_file_name
        
        # check the config_file_name is available in the folder
        config_file_path = pathlib.Path(os.path.join(self.config_files_dir, self.config_file_name))
        if not config_file_path.is_file():
            return -2

        # append timestamp to name
        # this is the output file
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M")
        self.file_name = f"{self.file_name}_{timestamp}.bag"

        output_rogbag_file_path = os.path.join(self.output_bags_dir, self.file_name)
        
        ## SUB-FUNC to start recording
        print(f" ===> start RECORDING ... {output_rogbag_file_path}")

        run_cfgs = self.__config_file_yaml_parser(config_file_path)
        topics_arg = ""
        for topic in run_cfgs["topics"]:
            topics_arg = topics_arg + topic + " "
        
        ## rosbag record terminal cmd
        rosbag_record_cmd =  self.record_base_cmd + f"-O {output_rogbag_file_path} {topics_arg}"

        # print(f"  rosbag_record_cmd =  '{rosbag_record_cmd}'")

        process = subprocess.Popen(rosbag_record_cmd, stdin=subprocess.PIPE, shell=True, executable='/bin/bash')
        self.process_pid = process.pid

        print(f"  process_pid =  '{self.process_pid}'")

        ## ---
        self.state = RosbagState.RECORDING

        return 0
    

    def stop(self):
        """ stops the process running rosbag recording

        """

        if self.state is RosbagState.IDLE:
            return 0
        
        ## function to stop process

        if self.process_pid is not None:
            self.__signal_process_and_children(self.process_pid, signal.SIGINT, wait=True)

        # ----
    
        # update state
        self.state = RosbagState.IDLE
        self.file_name = self.file_name_orig
        self.process_pid = None

        return 0
    

    ##
    ##
    ##

    def __config_file_yaml_parser(self, config_file_path):
        """ reads the config yaml file
        # @param : config_file_path = path to the yaml config file
        #
        # @returns : data dic / list of the yaml file
        """

        data = None
        with open(config_file_path, 'r') as stream:
            try:
                data = yaml.safe_load(stream)
            except yaml.YAMLError as exc:
                print(exc)

        return data


    def __signal_process_and_children(self, pid, signal_to_send, wait=False):
        process = psutil.Process(pid)
        for children in process.children(recursive=True):

            if signal_to_send == 'suspend':
                children.suspend()
            elif signal_to_send == 'resume':
                children.resume()
            else:
                children.send_signal(signal_to_send)
        if wait:
            process.wait()