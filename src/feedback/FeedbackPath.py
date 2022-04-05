#!/usr/bin/env python

# Python Imports
from math import atan2
import numpy as np


################################################################################
# FeedbackCommand: Converts command signal to feedback signals
################################################################################
class FeedbackPath():


    # Initializer
    def __init__(self, implant_crop):

        # Crops images
        self.implant_crop = implant_crop

        # Human Interpretable Commands
        self.angle = None


    # Processes command signal
    def process(self, path):

        # Get angle of path
        dx = path[0, 1] - path[0, 0]
        dy = path[1, 1] - path[1, 0]
        self.angle = int(atan2(dy, dx)/np.pi*180)
        

    # Generate audio feedback signal
    def audio_feedback(self):

        if self.angle is None:
            return []
        
        text = ""
        # Turn if angle is beyond threshold
        if self.angle > 45:
            text = "Turn left by " + str(self.angle) + " degrees."
        elif self.angle < -45:
            text = "Turn right by " + str(np.abs(self.angle)) + " degrees."
        # Otherwise, walk forward
        else:
            text = "Walk forward."

        return [{'text': text, 'location': [0, 0, 0]}]


    # Generate haptics feedback signal
    def haptics_feedback(self):

        raise NotImplementedError


    # Generate visual feedback signal
    def visual_feedback(self):

        raise NotImplementedError
