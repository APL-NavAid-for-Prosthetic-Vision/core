#!/usr/bin/env python

# Python Imports
import numpy as np


################################################################################
# FeedbackCommand: Converts command signal to feedback signals
################################################################################
class FeedbackCommand():


    # Initializer
    def __init__(self, implant_crop):

        # Crops images
        self.implant_crop = implant_crop

        # Human Interpretable Commands
        self.linear = 0
        self.angular = 0


    # Processes command signal
    def process(self, command):

        # Convert from rtk command to human interpretable   
        # TODO: Programable thresholds
        # TODO: On the planning side, use a better model (i.e. straight lines)
        if abs(command["turn_angle_velocity"]) < 0.45:
            if command["speed"] > 0.65:
                self.linear = 1
                self.angular = 0
            elif command["speed"] < 0.65 and command["speed"] > -0.10: 
                self.linear = 0
                self.angular = 0                  
            elif command["speed"] < -0.10:
                self.linear = -1
                self.angular = 0  
        elif command["turn_angle_velocity"] > 0.45:
            self.linear = 0
            self.angular = 1   
        if command["turn_angle_velocity"] < -0.45:
            self.linear = 0
            self.angular = -1   


    # Generate audio feedback signal
    def audio_feedback(self):

        text = ""
        if self.angular == -1:
            text = "Turn right"
        elif self.angular == 0:
            if self.linear == -1:
                text = "Turn around."
            elif self.linear == 0:
                return []
            elif self.linear == 1:
                text = "Move forward."
            else:
                return []
        elif self.angular == 1:
            text = "Turn left."
        else:
            return []

        return [{'text': text, 'location': [0, 0, 0]}]


    # Generate haptics feedback signal
    def haptics_feedback(self):

        raise NotImplementedError


    # Generate visual feedback signal
    def visual_feedback(self):

        raise NotImplementedError
