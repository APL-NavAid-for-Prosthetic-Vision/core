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

import shlex

import rospy


class RosbagState(Enum):
    IDLE = 0
    RECORDING = 1


class RosbagRecorder:
    """ enables the ability to record rosbags
    this will record the list of topics specified in the config file  

    """
    
    def __init__(self, configs):
        
        self.state = RosbagState.IDLE

        # rosbag output file
        self.rosbag_output_file_prefix = "" # filename prefix only, without parent directories, timestamp, or file extension
        self.rosbag_output_file = ""        # full path to file
        # rosbag config file        
        self.rosbag_config_file = ""        # full path to file

        # set rosbag output directory
        self.user_home_dir = pathlib.Path.home()
        self.rosbag_output_dir = os.path.join(self.user_home_dir, configs["rosbag_output_dir"])
        # create folder if needed
        if not os.path.isdir(self.rosbag_output_dir):
            os.makedirs(self.rosbag_output_dir)

        # set default search directory for rosbag config files
        #  Note: this value is referenced externally
        self.project_root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
        self.default_rosbag_config_dir = os.path.join(self.project_root_dir, configs["default_rosbag_config_dir"])

        ## 
        self.record_base_cmd = "rosbag record"
        self.process_pid = None

    
    def start(self, rosbag_output_file_prefix:str="", rosbag_config_file:str=""):
        """ start function
        if possible starts the rosbag recording.

        params:
        rosbag_output_file_prefix= string with prefix name of the rosbag to save
        rosbag_config_file= string with the config file to use for rosbag
        """

        if self.state is RosbagState.RECORDING:
            rospy.logwarn(f"RosbagRecorder: recording for {self.rosbag_output_file_prefix} is already in progress; could not begin new recording for {rosbag_output_file_prefix}")
            return
        
        # config file validation
        if not os.path.exists(rosbag_config_file):
            rospy.logerr("RosbagRecorder: config file {rosbag_config_file} doesn't exist !!")
            return
        
        # create full path to output file
        #  append timestamp and file extension
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        output_filename = f"{rosbag_output_file_prefix}_{timestamp}.bag"
        #  add parent folder
        rosbag_output_file = os.path.join(self.rosbag_output_dir, output_filename)
        
        # get list of topics to record from rosbag config file
        rosbag_cfgs = self.__config_file_yaml_parser(rosbag_config_file)
        topics_arg = ""
        for topic in rosbag_cfgs["topics"]:
            topics_arg = f"{topics_arg} {topic}"
             
        # create terminal command to begin rosbag recording
        rosbag_record_cmd =  f"{self.record_base_cmd} -O {rosbag_output_file} {topics_arg}"

        rosbag_record_cmd = shlex.split(rosbag_record_cmd)

        #rospy.loginfo(f" rosbag_record_cmd: {rosbag_record_cmd}")

        ## Initiate process to start recording
        #rospy.logwarn(f"RosbagRecorder  starting process cmd: '{rosbag_record_cmd}'...")
        #process = subprocess.Popen(rosbag_record_cmd, bufsize=0, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, shell=True, executable='/bin/bash')
        # self.process = subprocess.Popen(rosbag_record_cmd, shell=True, executable='/bin/bash')
        self.process = subprocess.Popen(rosbag_record_cmd)
        
        self.process_pid = self.process.pid
        #print(f"  process_pid =  '{self.process_pid}'")

        # update state
        self.rosbag_output_file_prefix = rosbag_output_file_prefix
        self.rosbag_output_file = rosbag_output_file
        self.rosbag_config_file = rosbag_config_file
        self.state = RosbagState.RECORDING
    

    def stop(self):
        """ stops the process running rosbag recording

        """

        if self.state is RosbagState.IDLE:
            #rospy.logwarn(f"RosbagRecorder: recording was already stopped")
            return
        
        ## function to stop process

        self.process.send_signal(signal.SIGINT)

        try:
            self.process.wait(timeout=3)
            #rospy.loginfo(" wait return ..")
        except subprocess.TimeoutExpired as e:
            rospy.logwarn(f"  subprocess wait timeout  ... {e}")

        
        if self.process.poll is None:
            self.__signal_process_and_children(self.process_pid, signal.SIGINT, wait=True)

            try:
                self.process.wait(timeout=3)
                #rospy.loginfo(" wait return 2 ..")
            except subprocess.TimeoutExpired as e:
                rospy.logwarn(f"  subprocess wait timeout  ... {e}")
        
                # SIGTERM
                self.process.terminate()

        # ----
    
        rospy.loginfo(f" ===>  ({self.process_pid})ROSBAG RECORDING STOPPED : {self.rosbag_output_file}")

        # update state
        self.state = RosbagState.IDLE
        self.process_pid = None
        self.process = None
        

    def is_rosbag_recording(self):
        """ return true if a rosbag recording is in progress
        """
        return self.state is RosbagState.RECORDING

    ##
    ##
    ##

    def __config_file_yaml_parser(self, rosbag_config_file):
        """ reads the config yaml file
        # @param : rosbag_config_file = path to the yaml config file
        #
        # @returns : data dic / list of the yaml file
        """

        data = None
        with open(rosbag_config_file, 'r') as stream:
            try:
                data = yaml.safe_load(stream)
            except yaml.YAMLError as exc:
                print(exc)

        return data


    def __signal_process_and_children(self, pid, signal_to_send, wait=False):
        process = psutil.Process(pid)
        for children in process.children(recursive=True):
            print(f" ==> child: ")
            if signal_to_send == 'suspend':
                children.suspend()
            elif signal_to_send == 'resume':
                children.resume()
            else:
                children.send_signal(signal_to_send)
        if wait:
            process.wait()